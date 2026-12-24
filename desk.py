#!/usr/bin/env python3
"""Private, explicitly approved browser access to the current desktop."""
import argparse
import i18n
from i18n import tr
import hmac
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
import platform
from pathlib import Path
import re
import secrets
import signal
import sys
import threading
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.4"
LEASE = 10
# Seconds: source settle, hold, threshold step, DnD handshake, target settle.
DRAG_TIMING = {
    "gnome": (.110, .110, .045, .300, .190),
    "slow": (.170, .170, .075, .460, .270),
    "fast": (.080, .080, .040, .215, .150),
}

# 40 uniform base32 characters = 200 bits. Avoid I/O/0/1 and case
# ambiguity in terminal fonts. Hyphens and copy/paste whitespace are formatting.
PAIR_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def new_pairing_code():
    return "".join(secrets.choice(PAIR_ALPHABET) for _ in range(40))


def format_pairing_code(code):
    return "-".join(code[i:i+5] for i in range(0, len(code), 5))


def normalize_pairing_code(value):
    if type(value) is not str or len(value) > 256:
        return None
    value = value.strip()
    for prefix in ("Pairing code:", "Код из терминала:"):
        if value.startswith(prefix):
            value = value[len(prefix):]
            break
    # Ignore harmless clipboard separators, but reject other alphabets,
    # punctuation, lookalikes and any extra text.
    value = re.sub(r"[\s\u200b\ufeff-]+", "", value)
    if not value.isascii():
        return None
    value = value.upper()
    if len(value) != 40 or any(c not in PAIR_ALPHABET for c in value):
        return None
    return value


def valid(e):
    def integer(x, lo, hi):
        return type(x) is int and lo <= x <= hi
    def fraction(x):
        return type(x) in (int, float) and 0 <= x <= 1
    if not isinstance(e, list) or not e or not isinstance(e[0], str):
        return False
    if e[0] == "release":
        return len(e) == 1
    if e[0] == "layout":
        return len(e) == 1
    if e[0] == "typing":
        return (len(e) == 2 and isinstance(e[1], list) and 1 <= len(e[1]) <= 24
                and all(isinstance(k, list) and len(k) == 2
                        and integer(k[0], 1, 248) and type(k[1]) is bool for k in e[1]))
    if e[0] == "drag":
        return (len(e) in (5, 6) and all(map(fraction, e[1:5]))
                and (len(e) == 5 or (isinstance(e[5], str) and e[5] in DRAG_TIMING)))
    if len(e) != 3:
        return False
    typ, a, b = e
    if typ == "move":
        return fraction(a) and fraction(b)
    if typ == "wheel":
        return integer(a, 0, 1) and integer(b, -8, 8)
    if not integer(b, 0, 1):
        return False
    if typ == "key":
        return integer(a, 1, 248)
    if typ == "button":
        return integer(a, 272, 274)
    return typ == "symbol" and (integer(a, 32, 126) or
        integer(a, 160, 255) or integer(a, 0x1000100, 0x110FFFF))


class Desk:
    def __init__(self, backend, fps, width, host_platform="linux"):
        self.host_platform = host_platform
        self.factory, self.fps, self.width = backend, fps, width
        self.secret, self.cookie = new_pairing_code(), secrets.token_urlsafe(32)
        self.instance = secrets.token_hex(4).upper()
        self.lock = threading.RLock()
        self.backend = None
        self.state, self.note = "off", ""
        self.last = self.retry = 0
        self.held = set()
        self.pairing_failures = 0
        threading.Thread(target=self.watchdog, daemon=True).start()

    def watchdog(self):
        while True:
            time.sleep(.5)
            with self.lock:
                if self.backend and self.backend.closed.is_set():
                    self.stop(tr("The system or capture source closed the session.", "Система или источник закрыл сеанс."))
                elif self.backend and time.monotonic() - self.last > LEASE:
                    self.stop(tr("Browser connection was lost. Session closed.", "Связь с браузером прервалась. Сеанс закрыт."))

    def pair(self, secret):
        with self.lock:
            now = time.monotonic()
            if now < self.retry:
                return "locked", max(1, math.ceil(self.retry-now))
            candidate = normalize_pairing_code(secret)
            if candidate is not None and hmac.compare_digest(candidate, self.secret):
                self.pairing_failures = 0
                self.retry = 0
                return "ok", 0
            self.pairing_failures += 1
            if self.pairing_failures % 5 == 0:
                self.retry = now + 10
                return "locked", 10
            return ("format" if candidate is None else "incorrect"), 0

    def start(self):
        with self.lock:
            if self.backend:
                return False
            backend = self.backend = self.factory(self.fps, self.width)
            self.state, self.note, self.last = "waiting", "", time.monotonic()
            threading.Thread(target=self.worker, args=(backend,), daemon=True).start()
            return True

    def worker(self, backend):
        failure = None
        try:
            backend.start()
        except Exception as error:
            failure = str(error)
        with self.lock:
            obsolete = backend is not self.backend
            if not obsolete and failure:
                self.stop(failure)
            elif not obsolete:
                self.state = "on"
        if obsolete or failure:
            backend.dispose()

    def stop(self, note=None):
        if note is None:
            note = tr("Session closed.", "Сеанс закрыт.")
        with self.lock:
            backend = self.backend
            ready = self.state == "on"
            if backend and ready:
                self.release()
            self.backend = None
            self.state, self.note = "off", note
            if backend:
                if ready:
                    backend.dispose()
                else:
                    backend.stop()  # worker disposes once the pending request exits

    def release(self):
        if self.backend and not self.backend.closed.is_set():
            for kind, code in sorted(self.held, reverse=True):
                try:
                    self.backend.event((kind, code, 0))
                except Exception:
                    break
        self.held.clear()

    def quick_drag(self, x, y, tx, ty, profile="gnome"):
        backend = self.backend
        w, h = backend.size
        distance = math.hypot((tx-x)*w, (ty-y)*h)
        if distance < 1:
            return
        if ("button", 272) in self.held:
            self.release()
        settle, hold, step, handshake, drop = DRAG_TIMING[profile]
        def pause(seconds):
            if backend.closed.wait(seconds):
                raise RuntimeError(tr("The system closed the session.", "Система закрыла сеанс."))
        def move_toward(ratio):
            backend.event(("move", x + (tx-x)*ratio, y + (ty-y)*ratio))
        try:
            backend.event(("move", x, y))
            pause(settle)
            self.held.add(("button", 272))
            backend.event(("button", 272, 1))
            pause(hold)
            move_toward(min(.55, 14 / distance))
            pause(step)
            move_toward(min(.90, 30 / distance))
            # GNOME/DING needs time to establish the drag after crossing its threshold.
            pause(handshake)
            backend.event(("move", tx, ty))
            pause(drop)
        finally:
            if ("button", 272) in self.held:
                try:
                    backend.event(("button", 272, 0))
                except Exception:
                    if not backend.closed.is_set():
                        raise
                self.held.discard(("button", 272))

    def text_keys(self, strokes):
        self.release()
        backend = self.backend
        def key(code, down):
            entry = ("key", code)
            if down:
                self.held.add(entry)
            backend.event(("key", code, down))
            if not down:
                self.held.discard(entry)
        def pause(seconds):
            if backend.closed.wait(seconds):
                raise RuntimeError(tr("The system closed the session.", "Система закрыла сеанс."))
        try:
            for code, shift in strokes:
                if shift:
                    key(42, 1)
                    pause(.008)
                key(code, 1)
                pause(.018)
                key(code, 0)
                if shift:
                    key(42, 0)
                pause(.007)
        finally:
            self.release()

    def switch_layout(self):
        self.release()
        backend = self.backend
        modifier = 29 if self.host_platform == "macos" else 125
        self.held.add(("key",modifier))
        try:
            backend.event(("key",modifier,1))
            self.held.add(("key",57))
            backend.event(("key",57,1))
            backend.closed.wait(.065)
            backend.event(("key",57,0))
            self.held.discard(("key",57))
        finally:
            self.release()

    def input(self, events):
        with self.lock:
            if not self.backend or self.state != "on" or self.backend.closed.is_set():
                return False
            for event in events:
                k = tuple(event[:2])
                try:
                    if event[0] == "typing":
                        self.text_keys(event[1])
                        continue
                    if event[0] == "layout":
                        self.switch_layout()
                        continue
                    if event[0] == "drag":
                        self.quick_drag(*event[1:])
                        continue
                    if event[0] == "release":
                        self.release()
                        continue
                    if event[0] in ("key", "button", "symbol"):
                        down = event[2] == 1
                        if down == (k in self.held):
                            continue
                        if down:
                            self.held.add(k)
                    self.backend.event(tuple(event))
                    if event[0] in ("key", "button", "symbol") and not event[2]:
                        self.held.discard(k)
                except Exception:
                    self.stop(tr("Could not send input to the system.", "Не удалось передать ввод в систему."))
                    return False
            return True

    def status(self):
        with self.lock:
            self.last = time.monotonic()
            return {"state": self.state, "note": self.note, "fps": self.fps, "platform": self.host_platform}


ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/keys.js": ("keys.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "FaraDesk"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(8)
    def log_message(self, *_):
        pass

    @property
    def desk(self):
        return self.server.desk

    def send(self, code, data=b"", ctype="application/json; charset=utf-8", cookie=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        if data:
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                self.close_connection = True

    def reply(self, code, data, **kw):
        self.send(code, json.dumps(data, ensure_ascii=False).encode(), **kw)

    def verify_host(self):
        host = self.headers.get("Host", "")
        self.origin = self.server.hosts.get(host)
        forwarded = self.headers.get("X-Forwarded-Host")
        if forwarded is not None:
            expected = self.server.tunnel_host
            remote = self.headers.get("X-Forwarded-Proto") == "https"
            allowed = self.origin is not None and forwarded == expected and remote
            self.origin = "https://" + expected if allowed else None
        if not self.origin:
            self.close_connection = True
            self.reply(403, {"error": tr("Invalid site address.", "Недопустимый адрес сайта.")})
            return False
        return True

    def auth(self):
        jar = cookies.SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
            val = jar["desk"].value
            return val.isascii() and hmac.compare_digest(val, self.desk.cookie)
        except (KeyError, cookies.CookieError):
            return False

    def do_GET(self):
        if not self.verify_host():
            return
        path = urlsplit(self.path).path
        if path in ASSETS:
            file, kind = ASSETS[path]
            if path == "/" and i18n.language == "en":
                file = "index.en.html"
            data = (ROOT / "web" / file).read_bytes()
            if path == "/":
                # Display only an independent, public instance identifier.
                data = data.replace(b"__INSTANCE__", self.desk.instance.encode("ascii"))
            return self.send(200, data, kind)
        if not self.auth():
            return self.reply(401, {"error": tr("A pairing code from the terminal is required.", "Нужен код из терминала.")})
        if path == "/api/status":
            return self.reply(200, self.desk.status())
        if path == "/api/frame":
            with self.desk.lock:
                b = self.desk.backend
                frame = b.frame if b and self.desk.state == "on" and not b.closed.is_set() else None
            return self.send(200, frame, "image/jpeg") if frame else self.send(204)
        self.send(404)

    def body(self):
        if (self.headers.get_content_type() != "application/json" or
                self.headers.get("Transfer-Encoding") or
                len(self.headers.get_all("Content-Length", [])) != 1):
            raise ValueError()
        size = int(self.headers["Content-Length"])
        if not 2 <= size <= 8192:
            raise ValueError()
        result = json.loads(self.rfile.read(size))
        if not isinstance(result, dict):
            raise ValueError()
        return result

    def do_POST(self):
        if not self.verify_host():
            return
        if self.headers.get("Origin") != self.origin:
            self.close_connection = True
            return self.reply(403, {"error": tr("Invalid request origin.", "Недопустимый источник запроса.")})
        try:
            body = self.body()
        except (ValueError, KeyError, TimeoutError, RecursionError):
            self.close_connection = True
            return self.reply(400, {"error": tr("Invalid request.", "Невалидный запрос.")})
        path = urlsplit(self.path).path
        flags = "; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if self.origin.startswith("https:") else "")
        if path == "/api/pair":
            result, retry = self.desk.pair(body.get("secret"))
            if result == "locked":
                return self.reply(429, {"error": tr(f"Too many attempts. Wait {retry} seconds, then try the current code.",
                                                       f"Слишком много попыток. Подожди {retry} сек. и введи текущий код."),
                                        "retry_after": retry})
            if result == "format":
                return self.reply(403, {"error": tr("Invalid code format. Copy the full pairing code from the terminal (40 letters/digits).",
                                                       "Неверный формат. Скопируй полный код из терминала (40 букв/цифр).")})
            if result == "incorrect":
                return self.reply(403, {"error": tr("Incorrect code. Compare the instance ID with the terminal; use the current pairing code.",
                                                       "Код не совпадает. Сверь ID экземпляра с терминалом и введи текущий код.")})
            return self.reply(200, {"ok": True}, cookie="desk=" + self.desk.cookie + flags)
        if not self.auth():
            return self.reply(401, {"error": tr("A pairing code from the terminal is required.", "Нужен код из терминала.")})
        if path == "/api/start":
            return self.reply(202 if self.desk.start() else 409, {"ok": True})
        if path in ("/api/stop", "/api/logout"):
            self.desk.stop()
            cookie = None
            if path.endswith("logout"):
                with self.desk.lock:
                    self.desk.cookie = secrets.token_urlsafe(32)
                cookie = "desk=; Max-Age=0" + flags
            return self.reply(200, {"ok": True}, cookie=cookie)
        if path == "/api/input":
            events = body.get("events")
            if (not isinstance(events, list) or not 1 <= len(events) <= 64
                    or not all(map(valid, events))
                    or (any(e[0] in ("drag","typing","layout") for e in events) and len(events) != 1)):
                return self.reply(400, {"error": tr("Invalid input event.", "Невалидное событие.")})
            if not self.desk.input(events):
                return self.reply(409, {"error": tr("No active session.", "Нет активного сеанса.")})
            return self.send(204)
        self.send(404)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, port, desk, tunnel=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.desk = desk
        self.hosts = {f"{host}:{self.server_port}": f"http://{host}:{self.server_port}"
                      for host in ("127.0.0.1", "localhost")}
        self.tunnel_host = tunnel.removeprefix("https://") if tunnel else None
        if tunnel:
            self.hosts[self.tunnel_host] = tunnel


def select_backend(requested="auto", system=None, release=None, environ=None):
    """Select an adapter for the actual host, never silently cross OS boundaries."""
    system = sys.platform if system is None else system
    release = platform.release() if release is None else release
    environ = os.environ if environ is None else environ
    if system.startswith("linux") and ("microsoft" in release.lower() or environ.get("WSL_INTEROP") or environ.get("WSL_DISTRO_NAME")):
        raise ValueError(tr("WSL cannot control the Windows desktop. Run start-windows.bat in native Windows, not WSL.", "WSL не поддерживает управление рабочим столом Windows. Запусти start-windows.bat в обычном Windows, не в WSL."))
    actual = {"win32": "windows", "darwin": "macos"}.get(system)
    if system.startswith("linux"):
        actual = "hyprland" if environ.get("HYPRLAND_INSTANCE_SIGNATURE") or "hyprland" in environ.get("XDG_CURRENT_DESKTOP", "").lower() else "linux"
    if not actual:
        raise ValueError(tr(f"Unsupported operating system: {system}.", f"Неподдерживаемая ОС: {system}."))
    if requested != "auto" and requested != actual:
        raise ValueError(tr(f"This launcher targets {requested}, but the current system is {actual}. Use the launcher for your system.", f"Этот запуск предназначен для {requested}, сейчас {actual}. Используй файл запуска для своей системы."))
    return actual


def main():
    # Frozen Windows console programs do not reliably honor PYTHONIOENCODING.
    # Cyrillic startup messages must also be encodable when stdout is redirected.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    i18n.configure_language(sys.argv[1:])
    parser = argparse.ArgumentParser(description=tr(__doc__, "Приватный доступ к рабочему столу через браузер с явным разрешением владельца."))
    parser.add_argument("--lang", choices=i18n.LANGUAGES, help=tr("Interface and terminal language", "Язык интерфейса и терминала"))
    parser.add_argument("--version", action="version", version=f"FaraDesk {VERSION}")
    parser.add_argument("--backend", choices=("auto","linux","windows","macos","hyprland"), default="auto", help=tr("Explicit adapter selection for your operating system", "Явный выбор интерфейса для своей ОС"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--fps", type=int, default=12, choices=range(3, 25), metavar="3–24")
    parser.add_argument("--width", type=int, default=1280, choices=range(480, 1921), metavar="480–1920")
    parser.add_argument("--tunnel-origin", help=tr("Exact HTTPS URL of your private Tailscale Serve proxy", "Точный HTTPS URL приватного Tailscale Serve"))
    args = parser.parse_args()
    if args.tunnel_origin and not re.fullmatch(r"https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net", args.tunnel_origin):
        parser.error(tr("--tunnel-origin expects the exact https://computer.network.ts.net URL without a trailing slash", "--tunnel-origin ожидает точный адрес https://компьютер.сеть.ts.net без /"))
    try:
        selected = select_backend(args.backend)
    except ValueError as error:
        parser.error(str(error))
    if selected in ("windows", "macos"):
        from native import Native
        factory = Native
    elif selected == "hyprland":
        try:
            from hyprland import Hyprland
        except ImportError as error:
            parser.error(tr(f"Hyprland adapter unavailable: {error}", f"Адаптер Hyprland недоступен: {error}"))
        factory = Hyprland
    else:
        from portal import Portal
        factory = Portal
    try:
        server = Server(args.port, Desk(factory, args.fps, args.width, selected), args.tunnel_origin)
    except OSError as error:
        parser.exit(1, tr(f"Cannot bind port {args.port}: {error}. Stop your previous instance or use --port 8766.\n",
                           f"Не удалось открыть порт {args.port}: {error}. Останови предыдущий экземпляр или укажи --port 8766.\n"))
    with server:
        print(f"FaraDesk {VERSION} [{selected}]: http://127.0.0.1:{server.server_port}\n"
              + tr("Pairing code: ", "Код из терминала: ") + format_pairing_code(server.desk.secret) + "\n"
              + tr("Instance ID: ", "ID экземпляра: ") + server.desk.instance + "\n"
              + tr("Ctrl+C: stop the server.", "Ctrl+C: остановить всё."), flush=True)
        if args.tunnel_origin:
            print(tr(f"Private HTTPS proxy also allowed: {args.tunnel_origin}", f"Дополнительно разрешён HTTPS-адрес приватного прокси: {args.tunnel_origin}"), flush=True)
        def quit_server(*_):
            raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, quit_server)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.desk.stop()
if __name__ == "__main__":
    main()
