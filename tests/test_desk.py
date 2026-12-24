import http.client
import json
import threading
import time
import unittest

from desk import Desk, Server, valid, DRAG_TIMING, select_backend, format_pairing_code
from tests.fixtures import FixtureCapture


class TestServer(unittest.TestCase):
    def setUp(self):
        self.desk = Desk(FixtureCapture, 12, 1280)
        self.server = Server(0, self.desk, "https://pc.tailnet.ts.net")
        self.port = self.server.server_port
        self.origin = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.server.serve_forever,args=(.01,),daemon=True).start()

    def tearDown(self):
        self.desk.stop()
        self.server.shutdown()
        self.server.server_close()

    def request(self, path, body=None, cookie=None, **headers):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            head = {}
            if cookie:
                head["Cookie"] = cookie
            if body is not None:
                head.update({"Content-Type":"application/json","Origin":self.origin})
            head.update(headers)
            conn.request("GET" if body is None else "POST", path,
                         json.dumps(body) if body is not None else None, head)
            r=conn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            conn.close()

    def pair(self):
        status, headers, _ = self.request("/api/pair", {"secret":self.desk.secret})
        self.assertEqual(status, 200)
        return headers["Set-Cookie"].split(";")[0]

    def start(self, cookie):
        self.assertEqual(self.request("/api/start", {}, cookie)[0], 202)
        for _ in range(100):
            if self.desk.state == "on": return
            time.sleep(.01)
        self.fail("Mock failed to start")

    def test_production_status_does_not_expose_input_history(self):
        cookie=self.pair()
        self.start(cookie)
        self.assertEqual(self.request("/api/input", {"events":[["key",30,1]]}, cookie)[0],204)
        code, _, data=self.request("/api/status",cookie=cookie)
        self.assertEqual(code,200)
        self.assertEqual(set(json.loads(data)), {"state","note","fps","platform"})

    def test_auth_and_origin(self):
        self.assertEqual(self.request("/")[0],200)
        for route in ("status","frame"):
            self.assertEqual(self.request("/api/"+route)[0],401)
        for route in ("start","stop","input","logout"):
            self.assertEqual(self.request("/api/"+route,{})[0],401)
        self.assertEqual(self.request("/api/pair", {"secret":"wrong"})[0],403)
        self.assertEqual(self.request("/api/pair", {"secret":self.desk.secret},
                                      Origin="https://evil.example")[0],403)
        self.assertEqual(self.request("/", Host="evil.example")[0],403)
        c=self.pair()
        self.assertEqual(self.request("/api/start", {},c, Origin="https://evil.example")[0],403)

    def test_clipboard_code_and_instance(self):
        code = format_pairing_code(self.desk.secret)
        status, _, page = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(self.desk.instance.encode(), page)
        self.assertNotIn(self.desk.secret.encode(), page)
        self.assertNotIn(code.encode(), page)
        copied = "Pairing code: " + code.lower().replace("-", " \r\n\u200b") + "\n"
        self.assertEqual(self.request("/api/pair", {"secret": copied})[0],200)

    def test_reject_other_instances_and_lockout(self):
        another = Desk(FixtureCapture,12,1280)
        self.assertNotEqual(another.instance,self.desk.instance)
        for _ in range(4):
            self.assertEqual(self.request("/api/pair", {"secret": another.secret})[0],403)
        status, _, result = self.request("/api/pair", {"secret": another.secret})
        self.assertEqual(status,429)
        self.assertEqual(json.loads(result)["retry_after"],10)
        self.assertEqual(self.request("/api/pair", {"secret": self.desk.secret})[0],429)
        # Simulate the end of the actual enforced timeout, without real sleeping.
        self.desk.retry = time.monotonic()-1
        self.assertEqual(self.request("/api/pair", {"secret": self.desk.secret})[0],200)
        self.assertEqual(self.desk.pairing_failures,0)

    def test_unicode_lookalike_or_truncated_code_rejected(self):
        for candidate in (self.desk.secret[:-1], "А"+self.desk.secret[1:], "prefix "+self.desk.secret):
            self.assertEqual(self.request("/api/pair", {"secret": candidate})[0],403)

    def test_tunnel_cookie_secure_exact_origin(self):
        host = "pc.tailnet.ts.net"
        status, headers, _ = self.request("/api/pair", {"secret":self.desk.secret},
                                          Host=host, Origin="https://"+host)
        self.assertEqual(status,200)
        for flag in ("Secure","HttpOnly","SameSite=Strict"):
            self.assertIn(flag,headers["Set-Cookie"])
        self.assertEqual(self.request("/api/pair",{"secret":self.desk.secret},
                                      Host=host,Origin="http://"+host)[0],403)
        status, headers, _ = self.request("/api/pair", {"secret":self.desk.secret},
                                          Origin="https://"+host,
                                          **{"X-Forwarded-Host":host,"X-Forwarded-Proto":"https"})
        self.assertEqual(status,200)
        self.assertIn("Secure",headers["Set-Cookie"])
        self.assertEqual(self.request("/", **{"X-Forwarded-Host":"evil.example",
                                              "X-Forwarded-Proto":"https"})[0],403)

    def test_frames_input_and_stop(self):
        cookie=self.pair()
        self.assertEqual(self.request("/api/frame",cookie=cookie)[0],204)
        self.assertEqual(self.request("/api/input",{"events":[["key",30,1]]},cookie)[0],409)
        self.start(cookie)
        status, headers, frame = self.request("/api/frame",cookie=cookie)
        self.assertEqual(status,200)
        self.assertEqual(headers["Content-Type"],"image/jpeg")
        self.assertTrue(frame.startswith(b"\xff\xd8"))
        events=[["move",.4,.6],["button",272,1],["wheel",0,2],["key",30,1],
                ["symbol",0x100042F,1],["symbol",0x100042F,0]]
        self.assertEqual(self.request("/api/input",{"events":events},cookie)[0],204)
        backend=self.desk.backend
        self.assertEqual(backend.events,[tuple(e) for e in events])
        self.assertEqual(self.request("/api/input",{"events":[["key",999,1]]},cookie)[0],400)
        self.assertEqual(self.request("/api/stop",{},cookie)[0],200)
        self.assertEqual(self.request("/api/frame",cookie=cookie)[0],204)
        self.assertIn(("button",272,0),backend.events)
        self.assertIn(("key",30,0),backend.events)
        self.assertTrue(backend.closed.is_set())

    def test_cyrillic_physical_strokes_and_switch(self):
        c = self.pair()
        self.start(c)
        b = self.desk.backend
        strokes = [[19, True], [48, False], [53, True]]
        payload = {"events": [["typing", strokes]]}
        self.assertEqual(self.request("/api/input", payload)[0], 401)
        self.assertEqual(self.request("/api/input", payload, c)[0], 204)
        self.assertEqual(b.events, [("key",42,1),("key",19,1),("key",19,0),("key",42,0),
                                     ("key",48,1),("key",48,0),
                                     ("key",42,1),("key",53,1),("key",53,0),("key",42,0)])
        self.assertEqual(self.request("/api/input", {"events":[["typing",[[19, 1]]]]}, c)[0], 400)
        self.assertEqual(self.request("/api/input", {"events":[["layout"]]}, c)[0], 204)
        self.assertEqual(b.events[-4:], [("key",125,1),("key",57,1),("key",57,0),("key",125,0)])
        self.assertFalse(self.desk.held)

    def test_typing_releases_keys_on_error(self):
        c = self.pair()
        self.start(c)
        b = self.desk.backend
        original = b.event
        def event(e):
            if e == ("key", 19, 1):
                raise OSError("test")
            original(e)
        b.event = event
        self.assertEqual(self.request("/api/input", {"events":[["typing",[[19,True]]]]}, c)[0], 409)
        self.assertIn(("key",42,0),b.events)
        self.assertFalse(self.desk.held)

    def test_drag_validates_coordinates_and_orders_events(self):
        c = self.pair()
        self.start(c)
        payload = {"events": [["drag", .1, .2, .8, .7]]}
        self.assertEqual(self.request("/api/input", payload)[0], 401)
        self.assertEqual(self.request("/api/input", payload, c)[0], 204)
        events = self.desk.backend.events
        self.assertEqual(events[0:2], [("move", .1, .2), ("button", 272, 1)])
        self.assertEqual(events[2][0], "move")
        self.assertTrue(.1 < events[2][1] < .8)
        self.assertEqual(events[3][0], "move")
        self.assertTrue(events[2][1] < events[3][1] < .8)
        self.assertEqual(events[4:], [("move", .8, .7), ("button", 272, 0)])
        self.assertFalse(self.desk.held)
        self.assertEqual(self.request("/api/input", {"events":[["drag", -.1, .2, .8, .7]]}, c)[0], 400)
        self.assertEqual(self.request("/api/input", {"events":payload["events"]*2}, c)[0], 400)

    def test_slow_preset_and_no_unvalidated_preset(self):
        c = self.pair()
        self.start(c)
        b = self.desk.backend
        waits = []
        b.closed.wait = lambda seconds: waits.append(seconds) or False
        for bad in ("custom", 2000, [], None):
            e = {"events": [["drag", .1, .2, .8, .7, bad]]}
            self.assertEqual(self.request("/api/input", e, c)[0], 400)
        e = {"events": [["drag", .1, .2, .8, .7, "slow"]]}
        self.assertEqual(self.request("/api/input", e, c)[0], 204)
        self.assertEqual(waits, list(DRAG_TIMING["slow"]))

    def test_drag_releases_on_move_error(self):
        c = self.pair()
        self.start(c)
        backend = self.desk.backend
        original = backend.event
        def event(e):
            if e == ("move", .8, .7):
                raise OSError("test pointer failure")
            original(e)
        backend.event = event
        self.assertEqual(self.request("/api/input", {"events":[["drag", .1, .2, .8, .7]]}, c)[0], 409)
        self.assertEqual(backend.events[-1], ("button", 272, 0))
        self.assertTrue(backend.closed.is_set())
        self.assertFalse(self.desk.held)

    def test_logout_revokes_cookie(self):
        cookie=self.pair()
        self.start(cookie)
        self.assertEqual(self.request("/api/logout",{},cookie)[0],200)
        self.assertEqual(self.request("/api/status",cookie=cookie)[0],401)
        self.assertEqual(self.desk.state,"off")

    def test_expired_lease(self):
        cookie=self.pair()
        self.start(cookie)
        with self.desk.lock:
            self.desk.last=time.monotonic()-11
        for _ in range(50):
            if self.desk.state=="off":break
            time.sleep(.02)
        self.assertEqual(self.desk.state,"off")

    def test_validate_reject_bad_types(self):
        for e in ([],["move",True,.8],["move",float('nan'),0],["wheel",0,20],["button",275,1],["key",29,-1],["noop",0,0],[{},0,0]):
            self.assertFalse(valid(e))


class TestBackendSelection(unittest.TestCase):
    def test_native_platforms_without_gnome(self):
        self.assertEqual(select_backend("windows", "win32", "", {}), "windows")
        self.assertEqual(select_backend("macos", "darwin", "", {}), "macos")
        self.assertEqual(select_backend("auto", "linux", "", {"XDG_CURRENT_DESKTOP":"Hyprland"}), "hyprland")
        self.assertEqual(select_backend("auto", "linux", "", {}), "linux")
        with self.assertRaises(ValueError):
            select_backend("windows", "linux", "", {})
        with self.assertRaisesRegex(ValueError, "WSL"):
            select_backend("auto", "linux", "microsoft-standard-WSL2", {})


if __name__=="__main__":
    unittest.main()
