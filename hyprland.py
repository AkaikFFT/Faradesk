"""Experimental, single-monitor Hyprland capture + locally authorized input.

ScreenCast uses xdg-desktop-portal-hyprland. The user must independently
approve input in the foreground terminal; no root, daemon or automatic
permission escalation is allowed. /dev/uinput access is a prerequisite.
"""
from i18n import tr
import json
import math
import os
import shutil
import subprocess
import threading
import time
import uuid

from native import terminal_consent
from portal import Portal, BUS, PATH, CAST, SESSION


def monitor_geometry(monitors):
    """Return one enabled monitor's layout identity and logical rectangle."""
    active = [m for m in monitors if not m.get("disabled", False)]
    if len(active) != 1:
        raise RuntimeError(tr("Hyprland: this adapter currently requires one enabled monitor.", "Hyprland: для этого адаптера нужен один активный монитор."))
    m = active[0]
    scale = float(m["scale"])
    if not math.isfinite(scale) or scale <= 0:
        raise RuntimeError(tr("Hyprland: invalid monitor scale.", "Hyprland: неверный масштаб монитора."))
    transform = int(m.get("transform", 0))
    if transform not in range(8):
        raise RuntimeError(tr("Hyprland: unrecognized monitor transform.", "Hyprland: неизвестный поворот монитора."))
    w, h = int(m["width"]), int(m["height"])
    if transform in (1, 3, 5, 7):
        w, h = h, w
    w, h = math.floor(w / scale), math.floor(h / scale)
    if min(w, h) <= 0:
        raise RuntimeError(tr("Hyprland: invalid monitor dimensions.", "Hyprland: неверный размер монитора."))
    return (m["name"], int(m["x"]), int(m["y"]), w, h, transform, scale)


class Hyprland(Portal):
    def __init__(self, fps, width):
        super().__init__(fps, width)
        self.input_lock = threading.RLock()
        self.keyboard = self.mouse = None
        self.keys, self.buttons = set(), set()
        self.geometry = None

    def cli(self, *args):
        try:
            result = subprocess.run([self.hyprctl, *args], check=True,
                                    capture_output=True, text=True, timeout=1)
            return result.stdout.strip()
        except (OSError, subprocess.SubprocessError) as error:
            raise RuntimeError(tr("Hyprland: compositor command failed; reconnect.", "Hyprland: команда композитора не выполнена; подключись заново.")) from error

    def layout(self):
        return monitor_geometry(json.loads(self.cli("-j", "monitors")))

    def verify_layout(self):
        if self.layout() != self.geometry:
            self.closed.set()
            raise RuntimeError(tr("Hyprland: monitor changed; reconnect and approve again.", "Hyprland: монитор изменился; подключись и подтверди снова."))

    def request(self, *args):
        try:
            return super().request(*args)
        except RuntimeError as error:
            raise RuntimeError(str(error).replace("GNOME", "Hyprland")) from error

    def start(self):
        if os.geteuid() == 0:
            raise RuntimeError(tr("Hyprland: never run FaraDesk as root.", "Hyprland: не запускай FaraDesk как root."))
        if (os.environ.get("XDG_SESSION_TYPE") != "wayland" or
                not os.environ.get("WAYLAND_DISPLAY") or
                not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")):
            raise RuntimeError(tr("Run FaraDesk in your local Hyprland Wayland session.", "Запусти FaraDesk в локальном сеансе Hyprland Wayland."))
        self.hyprctl = shutil.which("hyprctl")
        if not self.hyprctl:
            raise RuntimeError(tr("Hyprland: hyprctl is missing.", "Hyprland: отсутствует hyprctl."))
        if not os.access("/dev/uinput", os.W_OK):
            raise RuntimeError(tr("Hyprland: no /dev/uinput permission. See the installation guide; do not run as root.", "Hyprland: нет доступа к /dev/uinput. См. инструкцию; не запускай как root."))
        try:
            import evdev
            import gi
            gi.require_version("Gst", "1.0")
            from gi.repository import Gio, GLib, Gst
        except (ImportError, ValueError) as error:
            raise RuntimeError(tr("Hyprland: install Python evdev, GI and GStreamer/PipeWire; see README.", "Hyprland: установи Python evdev, GI и GStreamer/PipeWire; см. README.")) from error

        self.geometry = self.layout()
        terminal_consent(self.closed)
        if self.closed.is_set():
            raise RuntimeError(tr("Session cancelled.", "Сеанс отменён."))
        self.Gio, self.GLib, self.Gst = Gio, GLib, Gst
        self.ctx = GLib.MainContext.new()
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        opts = {"session_handle_token": GLib.Variant("s", "s" + uuid.uuid4().hex)}
        self.session = self.request(CAST, "CreateSession", "(a{sv})", (), opts)["session_handle"]
        opts = {"types": GLib.Variant("u", 1), "multiple": GLib.Variant("b", False)}
        if self.prop(CAST, "version", 1) >= 4:
            opts["persist_mode"] = GLib.Variant("u", 0)
        if self.prop(CAST, "AvailableCursorModes", 0) & 2:
            opts["cursor_mode"] = GLib.Variant("u", 2)
        self.request(CAST, "SelectSources", "(oa{sv})", (self.session,), opts)
        result = self.request(CAST, "Start", "(osa{sv})", (self.session, ""), {})
        streams = result.get("streams", [])
        if len(streams) != 1:
            raise RuntimeError(tr("Hyprland: one monitor must be approved in the capture dialog.", "Hyprland: в диалоге захвата нужно подтвердить один монитор."))
        self.node, properties = streams[0]
        if properties.get("source_type", 1) != 1:
            raise RuntimeError(tr("Hyprland: only monitor capture is supported.", "Hyprland: поддерживается только захват монитора."))
        self.verify_layout()
        _, x, y, w, h, _, _ = self.geometry
        if "position" in properties and tuple(properties["position"]) != (x, y):
            raise RuntimeError(tr("Hyprland: capture and monitor positions disagree.", "Hyprland: координаты захвата и монитора не совпадают."))
        self.size = w, h
        reported_size = properties.get("size", self.size)
        if min(reported_size) <= 0 or abs(reported_size[0]/reported_size[1] - w/h) > .05:
            raise RuntimeError(tr("Hyprland: capture and monitor aspect ratios disagree.", "Hyprland: пропорции захвата и монитора не совпадают."))
        variant, fds = self.bus.call_with_unix_fd_list_sync(
            BUS, PATH, CAST, "OpenPipeWireRemote", GLib.Variant("(oa{sv})", (self.session, {})),
            GLib.VariantType.new("(h)"), Gio.DBusCallFlags.NONE, 3000, None, None
        )
        self.fd = fds.get(variant.unpack()[0])
        Gst.init(None)
        fw = min(self.width, w)
        fh = max(1, round(fw * h / w))
        self.pipeline = Gst.parse_launch(
            f"pipewiresrc fd={self.fd} path={self.node} ! "
            "queue max-size-buffers=2 max-size-bytes=0 max-size-time=0 leaky=downstream ! "
            f"videorate drop-only=true max-rate={self.fps} ! videoconvertscale ! "
            f"video/x-raw,format=I420,width={fw},height={fh},pixel-aspect-ratio=1/1 ! "
            "jpegenc quality=68 ! appsink name=out sync=false max-buffers=1 drop=true"
        )
        self.sink = self.pipeline.get_by_name("out")
        self.msgbus = self.pipeline.get_bus()
        self.ctx.push_thread_default()
        try:
            self.subscription = self.bus.signal_subscribe(
                BUS, SESSION, "Closed", self.session, None, Gio.DBusSignalFlags.NONE,
                lambda *_: self.closed.set())
        finally:
            self.ctx.pop_thread_default()
        if self.closed.is_set() or self.pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError(tr("Hyprland: failed to start PipeWire capture.", "Hyprland: не удалось запустить захват PipeWire."))
        deadline = time.monotonic() + 8
        while not self.frame and time.monotonic() < deadline and not self.closed.is_set():
            self.pull()
        if not self.frame or self.closed.is_set():
            raise RuntimeError(tr("Hyprland: no approved video frame.", "Hyprland: нет разрешённого кадра."))
        self.verify_layout()
        # Not until both the terminal prompt and ScreenCast portal approved.
        with self.input_lock:
            if self.closed.is_set():
                raise RuntimeError(tr("Session cancelled.", "Сеанс отменён."))
            self.ec = evdev.ecodes
            self.keyboard = evdev.UInput({self.ec.EV_KEY: list(range(1, 249))},
                                         name="FaraDesk Hyprland keyboard")
            try:
                self.mouse = evdev.UInput({
                    self.ec.EV_KEY: [272, 273, 274],
                    self.ec.EV_REL: [self.ec.REL_X, self.ec.REL_Y, self.ec.REL_WHEEL,
                                     self.ec.REL_HWHEEL]},
                    name="FaraDesk Hyprland mouse")
            except Exception:
                self.keyboard.close()
                self.keyboard = None
                raise
        if self.closed.wait(.35):
            raise RuntimeError(tr("Session cancelled.", "Сеанс отменён."))
        self.pump_thread = threading.Thread(target=self.pump, daemon=True)
        self.pump_thread.start()

    def pump(self):
        next_check = 0
        try:
            while not self.closed.is_set():
                self.pull()
                if time.monotonic() >= next_check:
                    self.verify_layout()
                    next_check = time.monotonic() + 1
        except Exception:
            self.closed.set()
        finally:
            self.release_inputs()

    def event(self, event):
        with self.input_lock:
            if self.closed.is_set() or self.keyboard is None or self.mouse is None:
                raise RuntimeError(tr("Hyprland: no approved input session.", "Hyprland: нет разрешённого сеанса ввода."))
            try:
                self.verify_layout()
                if self.closed.is_set():
                    raise RuntimeError(tr("Session ended.", "Сеанс завершён."))
                typ = event[0]
                if typ == "move":
                    _, x, y, w, h, _, _ = self.geometry
                    tx = x + min(w-1, max(0, round(event[1]*w)))
                    ty = y + min(h-1, max(0, round(event[2]*h)))
                    if self.cli("dispatch", "movecursor", str(tx), str(ty)) != "ok":
                        raise RuntimeError(tr("Hyprland: movecursor is unsupported by this version.", "Hyprland: эта версия не поддерживает movecursor."))
                elif typ == "key":
                    self.emit_key(self.keyboard, self.keys, event[1], event[2])
                elif typ == "button":
                    self.emit_key(self.mouse, self.buttons, event[1], event[2])
                elif typ == "wheel":
                    axis, steps = event[1:]
                    rel = self.ec.REL_WHEEL if axis == 0 else self.ec.REL_HWHEEL
                    self.mouse.write(self.ec.EV_REL, rel, -steps if axis == 0 else steps)
                    self.mouse.syn()
                elif typ == "symbol":
                    raise RuntimeError(tr("Hyprland: use physical key events and the active keyboard layout.", "Hyprland: используй физические клавиши и активную раскладку."))
                else:
                    raise RuntimeError(tr("Hyprland: unknown input.", "Hyprland: неизвестное событие ввода."))
            except Exception:
                self.closed.set()
                self.release_inputs()
                raise

    def emit_key(self, device, held, code, down):
        if device is self.keyboard and code not in range(1, 249) or device is self.mouse and code not in (272,273,274):
            raise ValueError(tr("Unsupported key or button.", "Неподдерживаемая клавиша или кнопка."))
        if down:
            held.add(code)
        device.write(self.ec.EV_KEY, code, int(bool(down)))
        device.syn()
        if not down:
            held.discard(code)

    def release_inputs(self):
        with self.input_lock:
            for name, held in (("keyboard", self.keys), ("mouse", self.buttons)):
                device = getattr(self, name)
                if device is not None:
                    try:
                        for code in held:
                            try:
                                device.write(self.ec.EV_KEY, code, 0)
                            except OSError:
                                pass
                        device.syn()
                    except OSError:
                        pass
                    finally:
                        device.close()
                        setattr(self, name, None)
                        held.clear()

    def stop(self):
        self.closed.set()
        self.release_inputs()
        super().stop()
