"""Per-session GNOME Wayland access through XDG Desktop Portal."""
from i18n import tr
import os
import threading
import time
import uuid

BUS = "org.freedesktop.portal.Desktop"
PATH = "/org/freedesktop/portal/desktop"
REMOTE = "org.freedesktop.portal.RemoteDesktop"
CAST = "org.freedesktop.portal.ScreenCast"
REQUEST = "org.freedesktop.portal.Request"
SESSION = "org.freedesktop.portal.Session"


class Portal:
    def __init__(self, fps, width):
        self.fps, self.width = fps, width
        self.session = self.pipeline = self.bus = None
        self.pending = None
        self.fd = -1
        self.closed = threading.Event()
        self.frame = None
        self.size = (0, 0)
        self.node = 0

    def start(self):
        if os.environ.get("XDG_SESSION_TYPE") != "wayland" or not os.environ.get("WAYLAND_DISPLAY"):
            raise RuntimeError(tr("Launch from your own local GNOME Wayland terminal without sudo.", "Запусти из терминала в своём сеансе GNOME Wayland, без sudo."))
        try:
            import gi
            gi.require_version("Gst", "1.0")
            from gi.repository import Gio, GLib, Gst
        except (ImportError, ValueError) as error:
            raise RuntimeError(tr("Python GI or GStreamer is missing. See installation in README.", "Не хватает Python GI или GStreamer. См. установку в README.")) from error
        self.Gio, self.GLib, self.Gst = Gio, GLib, Gst
        self.ctx = GLib.MainContext.new()
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        opts = {"session_handle_token": GLib.Variant("s", "s" + uuid.uuid4().hex)}
        self.session = self.request(REMOTE, "CreateSession", "(a{sv})", (), opts)["session_handle"]
        opts = {"types": GLib.Variant("u", 3)}
        if self.prop(REMOTE, "version", 1) >= 2:
            opts["persist_mode"] = GLib.Variant("u", 0)
        self.request(REMOTE, "SelectDevices", "(oa{sv})", (self.session,), opts)
        opts = {"types": GLib.Variant("u", 1), "multiple": GLib.Variant("b", False)}
        if self.prop(CAST, "AvailableCursorModes", 0) & 2:
            opts["cursor_mode"] = GLib.Variant("u", 2)
        self.request(CAST, "SelectSources", "(oa{sv})", (self.session,), opts)
        result = self.request(REMOTE, "Start", "(osa{sv})", (self.session, ""), {})
        if result.get("devices", 0) & 3 != 3 or not result.get("streams"):
            raise RuntimeError(tr("GNOME did not approve screen, keyboard and mouse access.", "GNOME не разрешил экран, клавиатуру и мышь."))
        self.node, properties = result["streams"][0]
        self.size = properties.get("logical_size", properties.get("size", (0, 0)))
        if min(self.size) <= 0:
            raise RuntimeError(tr("GNOME did not report the logical monitor size.", "GNOME не сообщил логический размер монитора."))
        variant, fds = self.bus.call_with_unix_fd_list_sync(
            BUS, PATH, CAST, "OpenPipeWireRemote", GLib.Variant("(oa{sv})", (self.session, {})),
            GLib.VariantType.new("(h)"), Gio.DBusCallFlags.NONE, 3000, None, None
        )
        self.fd = fds.get(variant.unpack()[0])
        Gst.init(None)
        fw = min(self.width, int(self.size[0]))
        fh = max(1, round(fw * self.size[1] / self.size[0]))
        self.pipeline = Gst.parse_launch(
            f"pipewiresrc fd={self.fd} path={self.node} ! "
            f"queue max-size-buffers=2 max-size-bytes=0 max-size-time=0 leaky=downstream ! "
            f"videorate drop-only=true max-rate={self.fps} ! videoconvertscale ! "
            f"video/x-raw,format=I420,width={fw},height={fh},pixel-aspect-ratio=1/1 ! "
            "jpegenc quality=68 ! appsink name=out sync=false max-buffers=1 drop=true"
        )
        if self.closed.is_set():
            raise RuntimeError(tr("Session cancelled.", "Сеанс отменён."))
        self.sink = self.pipeline.get_by_name("out")
        self.msgbus = self.pipeline.get_bus()
        self.ctx.push_thread_default()
        try:
            self.subscription = self.bus.signal_subscribe(
                BUS, SESSION, "Closed", self.session, None,
                Gio.DBusSignalFlags.NONE, lambda *_: self.closed.set())
        finally:
            self.ctx.pop_thread_default()
        if self.pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError(tr("Could not start PipeWire capture.", "Не удалось запустить захват PipeWire."))
        deadline = time.monotonic() + 8
        while not self.frame and time.monotonic() < deadline and not self.closed.is_set():
            self.pull()
        if not self.frame:
            raise RuntimeError(tr("PipeWire did not deliver a frame.", "PipeWire не прислал кадр."))
        self.pump_thread = threading.Thread(target=self.pump, daemon=True)
        self.pump_thread.start()

    def call(self, interface, method, signature, args, path=PATH):
        return self.bus.call_sync(
            BUS, path, interface, method, self.GLib.Variant(signature, args),
            None, self.Gio.DBusCallFlags.NONE, 3000, None
        ).unpack()

    def prop(self, interface, name, default):
        try:
            return self.call("org.freedesktop.DBus.Properties", "Get", "(ss)", (interface, name))[0]
        except self.GLib.Error:
            return default

    def request(self, iface, method, sig, positional, options):
        token = "r" + uuid.uuid4().hex
        options["handle_token"] = self.GLib.Variant("s", token)
        sender = self.bus.get_unique_name()[1:].replace(".", "_")
        expected = f"{PATH}/request/{sender}/{token}"
        replies = {}
        def response(_bus, _name, path, _iface, _signal, params):
            replies[path] = params.unpack()
        self.ctx.push_thread_default()
        sub = self.bus.signal_subscribe(
            BUS, REQUEST, "Response", None, None, self.Gio.DBusSignalFlags.NONE, response)
        try:
            self.pending = expected
            if self.closed.is_set():
                raise RuntimeError(tr("Session cancelled.", "Сеанс отменён."))
            (actual,) = self.call(iface, method, sig, (*positional, options))
            self.pending = actual
            until = time.monotonic() + 90
            while actual not in replies and not self.closed.is_set() and time.monotonic() < until:
                while self.ctx.pending():
                    self.ctx.iteration(False)
                time.sleep(.025)
            code, result = replies.get(actual, (1, {}))
            if code or self.closed.is_set():
                try:
                    self.call(REQUEST, "Close", "()", (), actual)
                except self.GLib.Error:
                    pass
                raise RuntimeError(tr("GNOME permission was denied, cancelled or expired.", "Разрешение GNOME отклонено, отменено или истекло."))
            return result
        finally:
            self.pending = None
            self.bus.signal_unsubscribe(sub)
            self.ctx.pop_thread_default()

    def pull(self):
        while self.ctx.pending():
            self.ctx.iteration(False)
        sample = self.sink.emit("try-pull-sample", 200_000_000)
        if sample:
            b = sample.get_buffer()
            self.frame = b.extract_dup(0, b.get_size())
        msg = self.msgbus.pop_filtered(self.Gst.MessageType.ERROR | self.Gst.MessageType.EOS)
        if msg:
            self.closed.set()

    def pump(self):
        while not self.closed.is_set():
            try:
                self.pull()
            except Exception:
                self.closed.set()

    def event(self, event):
        typ = event[0]
        if typ == "move":
            method, signature = "NotifyPointerMotionAbsolute", "(oa{sv}udd)"
            rest = self.node, *(min(n - .01, p * n) for p, n in zip(event[1:], self.size))
        elif typ == "wheel":
            method, signature, rest = "NotifyPointerAxisDiscrete", "(oa{sv}ui)", event[1:]
        else:
            method = {"button": "NotifyPointerButton", "key": "NotifyKeyboardKeycode",
                      "symbol": "NotifyKeyboardKeysym"}[typ]
            signature, rest = "(oa{sv}iu)", event[1:]
        self.call(REMOTE, method, signature, (self.session, {}, *rest))

    def stop(self):
        self.closed.set()
        if self.bus:
            for path, iface in ((self.pending, REQUEST), (self.session, SESSION)):
                if path:
                    try:
                        self.call(iface, "Close", "()", (), path)
                    except self.GLib.Error:
                        pass

    def dispose(self):
        self.stop()
        if hasattr(self, "pump_thread"):
            self.pump_thread.join(timeout=1)
        if self.pipeline:
            self.pipeline.set_state(self.Gst.State.NULL)
        if hasattr(self, "subscription"):
            self.bus.signal_unsubscribe(self.subscription)
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1
