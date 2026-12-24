"""OS-native server startup smoke-test; no screen capture or input."""
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
import urllib.request
import json
from tempfile import TemporaryDirectory
from desk import select_backend
ROOT = Path(__file__).resolve().parents[1]

class CliSmoke(unittest.TestCase):
    def test_native_server_listens_before_consent(self):
        for lang in ("en", "ru"):
            with self.subTest(lang=lang):
                self.check_server(lang)

    def check_server(self, lang):
        backend=select_backend()
        env={**os.environ,"PYTHONIOENCODING":"utf-8"}
        with TemporaryDirectory() as temp:
            path=Path(temp)/"server.log"
            with path.open("wb") as stream:
                proc=subprocess.Popen([sys.executable,str(ROOT/"desk.py"),"--backend",backend,"--port","0","--lang",lang],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
                try:
                    import re
                    url=None
                    for _ in range(600):
                        data=path.read_text("utf-8",errors="replace")
                        match=re.search(r"http://127\.0\.0\.1:(\d+)",data)
                        code=re.search(r"(?:Pairing code|Код из терминала): ([A-Z2-9-]+)",data)
                        instance=re.search(r"(?:Instance ID|ID экземпляра): ([A-F0-9]{8})",data)
                        if match and code and instance and len(code.group(1).replace("-",""))==40:
                            url=match.group(0);break
                        if proc.poll() is not None:break
                        time.sleep(.05)
                    self.assertIsNotNone(url,"Server failed before handshake: "+re.sub(r"(?:Код из терминала|Pairing code): [^\r\n]+", "Код из терминала: [redacted]", data))
                    self.assertIn(backend, data)
                    with urllib.request.urlopen(url,timeout=3) as page:
                        self.assertEqual(page.status,200)
                        content=page.read()
                        self.assertIn(f'lang="{lang}"'.encode(),content)
                        self.assertIn(instance.group(1).encode(),content)
                    self.assertIn("Pairing code:" if lang=="en" else "Код из терминала:",path.read_text("utf-8"))
                    with self.assertRaises(urllib.error.HTTPError) as denied:
                        urllib.request.urlopen(url+"/api/frame",timeout=3)
                    self.assertEqual(denied.exception.code,401)
                    request=urllib.request.Request(url+"/api/pair",data=json.dumps({"secret":code.group(1)}).encode(),
                        headers={"Origin":url,"Content-Type":"application/json"},method="POST")
                    with urllib.request.urlopen(request,timeout=3) as reply:
                        self.assertEqual(reply.status,200)
                        cookie=reply.headers["Set-Cookie"].split(";",1)[0]
                    with urllib.request.urlopen(urllib.request.Request(url+"/api/status",headers={"Cookie":cookie}),timeout=3) as response:
                        self.assertEqual(json.load(response)["state"],"off")
                finally:
                    proc.terminate()
                    proc.wait(timeout=5)
