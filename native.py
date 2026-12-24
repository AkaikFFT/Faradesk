"""Experimental native desktop adapters for Windows and macOS.

Only the interactive user may start a capture/input session in their own console.
No service installation, elevated execution, clipboard access, or OS permission bypass.
"""
from i18n import tr
import io
import select
import sys
import threading
import time

CONSENT_LOCK = threading.Lock()
EXTENDED_WIN = {96:28,97:29,98:53,99:55,100:56,102:71,103:72,104:73,105:75,
                106:77,107:79,108:80,109:81,110:82,111:83,125:91,126:92,127:93}
MAC_KEYS = {
  1:53,2:18,3:19,4:20,5:21,6:23,7:22,8:26,9:28,10:25,11:29,12:27,13:24,
  14:51,15:48,16:12,17:13,18:14,19:15,20:17,21:16,22:32,23:34,24:31,25:35,
  26:33,27:30,28:36,29:59,30:0,31:1,32:2,33:3,34:5,35:4,36:38,37:40,38:37,
  39:41,40:39,41:50,42:56,43:42,44:6,45:7,46:8,47:9,48:11,49:45,50:46,
  51:43,52:47,53:44,54:60,55:67,56:58,57:49,58:57,59:122,60:120,61:99,
  62:118,63:96,64:97,65:98,66:100,67:101,68:109,71:89,72:91,73:92,74:78,
  75:86,76:87,77:88,78:69,79:83,80:84,81:85,82:82,83:65,86:10,87:103,
  88:111,96:76,97:62,98:75,100:61,102:115,103:126,104:116,105:123,106:124,
  107:119,108:125,109:121,110:114,111:117,125:55,126:54,
}

def win_scan(code):
    if code in EXTENDED_WIN:
        return EXTENDED_WIN[code], True
    if 1 <= code <= 88:
        return code, False
    raise ValueError(tr("Unsupported Windows key", "Неподдерживаемая клавиша Windows"))

def mac_key(code):
    if code not in MAC_KEYS:
        raise ValueError(tr("Unsupported macOS key", "Неподдерживаемая клавиша macOS"))
    return MAC_KEYS[code]


def terminal_consent(closed):
    if not sys.stdin.isatty():
        raise RuntimeError(tr("Run FaraDesk from your interactive local terminal.", "Запусти FaraDesk в интерактивном локальном терминале."))
    while not closed.is_set():
        if CONSENT_LOCK.acquire(timeout=.15):
            break
    else:
        raise RuntimeError(tr("Cancelled", "Отменено"))
    try:
        if closed.is_set():
            raise RuntimeError(tr("Cancelled", "Отменено"))
        # Discard stale responses before asking for fresh, local approval.
        if sys.platform=="win32":
            import msvcrt
            while msvcrt.kbhit(): msvcrt.getwch()
        else:
            import termios
            termios.tcflush(sys.stdin.fileno(),termios.TCIFLUSH)
        print(tr("\nBrowser requests screen viewing + input. Approve only your own request.", "\nБраузер запрашивает просмотр экрана и управление. Подтверждай только собственный запрос."), flush=True)
        print(tr("Press Y to approve (then Enter on macOS), or N to deny. 60 seconds.", "Нажми Y для разрешения (затем Enter на macOS) или N для отказа. 60 секунд."), flush=True)
        deadline=time.monotonic()+60
        while not closed.is_set() and time.monotonic()<deadline:
            value=None
            if sys.platform=="win32":
                import msvcrt
                if msvcrt.kbhit():
                    value=msvcrt.getwch()
                else:
                    closed.wait(.1)
            else:
                if select.select([sys.stdin],[],[],.15)[0]:
                    value=sys.stdin.readline().strip()
            if value is not None:
                if value.lower()=="y" and not closed.is_set():
                    print(tr("Approved. Keep this terminal open; Ctrl+C stops the server.", "Разрешено. Не закрывай терминал; Ctrl+C остановит сервер."),flush=True)
                    return
                if value.strip():
                    break
        raise RuntimeError(tr("Permission denied, cancelled, or expired.", "Разрешение отклонено, отменено или истекло."))
    finally:
        CONSENT_LOCK.release()


def windows_primary_monitor(monitors):
    """Select the real primary display (Win32 coordinates start at 0,0).

    MSS's index zero spans the virtual desktop; monitor index one is not
    guaranteed to be primary on every multi-monitor configuration.
    """
    displays = list(monitors[1:])
    if not displays:
        raise RuntimeError(tr("No interactive Windows display was found.", "Интерактивный дисплей Windows не найден."))
    for monitor in displays:
        if monitor.get("left") == 0 and monitor.get("top") == 0:
            return dict(monitor)
    return dict(displays[0])


def draw_windows_cursor(image, point, monitor, draw):
    """MSS GDI capture omits the pointer. Draw a small visible position marker."""
    if point is None:
        return
    x, y = point
    left, top = monitor["left"], monitor["top"]
    if not (left <= x < left + monitor["width"] and top <= y < top + monitor["height"]):
        return
    x = round((x-left) * image.width / monitor["width"])
    y = round((y-top) * image.height / monitor["height"])
    scale = max(.7, min(1.3, image.width/1280))
    points = [(x+round(dx*scale),y+round(dy*scale)) for dx,dy in
              ((0,0),(0,19),(5,14),(9,20),(12,18),(8,12),(15,12))]
    draw.Draw(image).polygon(points, fill="white", outline="black", width=1)


class WindowsInput:
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w
        self.c, self.u = c, c.WinDLL("user32", use_last_error=True)
        # Request per-monitor physical coordinates before the capture starts.
        # Windows can refuse a second DPI setting if one is already established.
        try:
            awareness = self.u.SetProcessDpiAwarenessContext
            awareness.argtypes = [c.c_void_p]
            awareness.restype = w.BOOL
            awareness(c.c_void_p(-4))  # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
        except AttributeError:
            try:
                c.WinDLL("shcore").SetProcessDpiAwareness(2)
            except (AttributeError, OSError):
                self.u.SetProcessDPIAware()
        self.u.SetCursorPos.argtypes = [c.c_int, c.c_int]
        self.u.SetCursorPos.restype = w.BOOL
        class CursorInfo(c.Structure):
            _fields_ = [("cbSize", w.DWORD), ("flags", w.DWORD),
                        ("hCursor", w.HANDLE), ("ptScreenPos", w.POINT)]
        self.CursorInfo = CursorInfo
        self.u.GetCursorInfo.argtypes = [c.POINTER(CursorInfo)]
        self.u.GetCursorInfo.restype = w.BOOL
        # Win32 INPUT is a union with pointer-sized dwExtraInfo; use ABI-correct size.
        class Mouse(c.Structure):
            _fields_=[("dx",w.LONG),("dy",w.LONG),("data",w.DWORD),("flags",w.DWORD),
                      ("time",w.DWORD),("extra",c.c_size_t)]
        class Key(c.Structure):
            _fields_=[("vk",w.WORD),("scan",w.WORD),("flags",w.DWORD),
                      ("time",w.DWORD),("extra",c.c_size_t)]
        class Hardware(c.Structure):
            _fields_=[("msg",w.DWORD),("low",w.WORD),("high",w.WORD)]
        class Payload(c.Union):
            _fields_=[("mouse",Mouse),("key",Key),("hardware",Hardware)]
        class Input(c.Structure):
            _fields_=[("type",w.DWORD),("payload",Payload)]
        self.Mouse,self.Key,self.Input = Mouse,Key,Input
        self.u.SendInput.argtypes=[w.UINT,c.POINTER(Input),c.c_int]
        self.u.SendInput.restype=w.UINT

    def send(self, typ, data):
        event=self.Input(type=typ)
        if typ: event.payload.key=data
        else: event.payload.mouse=data
        if self.u.SendInput(1,self.c.byref(event),self.c.sizeof(event))!=1:
            raise OSError(tr("Windows rejected input (secure or elevated desktop may be inaccessible).", "Windows отклонила ввод (защищённый рабочий стол или окно с повышенными правами могут быть недоступны)."))

    def cursor_position(self):
        info = self.CursorInfo()
        info.cbSize = self.c.sizeof(info)
        if self.u.GetCursorInfo(self.c.byref(info)) and info.flags & 1:
            return info.ptScreenPos.x, info.ptScreenPos.y
        return None

    def select_monitor(self, monitors):
        return windows_primary_monitor(monitors)

    def move(self,x,y):
        if not self.u.SetCursorPos(round(x), round(y)):
            raise OSError(tr("Windows rejected pointer position", "Windows отклонила позицию указателя"))

    def button(self,code,down):
        d,u={272:(2,4),273:(8,16),274:(32,64)}[code]
        self.send(0,self.Mouse(0,0,0,d if down else u,0,0))

    def wheel(self,axis,steps):
        delta=(-steps if axis==0 else steps)*120
        self.send(0,self.Mouse(0,0,delta & 0xffffffff,0x800 if axis==0 else 0x1000,0,0))

    def key(self,code,down):
        # Pause uses an E1 scan sequence; SendInput's extended-key bit is E0
        # only. Use its documented virtual key instead of inventing a scan.
        if code == 119:
            self.send(1,self.Key(0x13,0,0 if down else 2,0,0))
            return
        scan,extended=win_scan(code)
        self.send(1,self.Key(0,scan,8|(1 if extended else 0)|(0 if down else 2),0,0))


def require_macos_permissions(q, ax):
    """Request the normal macOS permissions, never bypass them.

    Called only after the owner has approved this session in the local terminal.
    A first-run application must request access to be added to System Settings;
    a preflight query alone does not register it.
    """
    if not hasattr(q, "CGPreflightScreenCaptureAccess"):
        raise RuntimeError(tr("FaraDesk requires macOS 10.15+ for screen recording permissions.", "Для разрешений захвата экрана FaraDesk требует macOS 10.15+."))
    if not q.CGPreflightScreenCaptureAccess():
        q.CGRequestScreenCaptureAccess()
    if not ax.AXIsProcessTrusted():
        ax.AXIsProcessTrustedWithOptions({ax.kAXTrustedCheckOptionPrompt: True})
    missing=[]
    if not q.CGPreflightScreenCaptureAccess():
        missing.append(tr("Screen & System Audio Recording (Screen Recording on older macOS)", "Запись экрана и системного звука (Запись экрана на старых macOS)"))
    if not ax.AXIsProcessTrusted():
        missing.append(tr("Accessibility", "Универсальный доступ"))
    if missing:
        raise RuntimeError(
            tr("macOS permissions required: ", "Требуются разрешения macOS: ") + "; ".join(missing) +
            tr(". Open System Settings → Privacy & Security, allow the Terminal/Python app shown by macOS, fully quit and relaunch FaraDesk, then connect again.", ". Открой Системные настройки → Конфиденциальность и безопасность, разреши доступ приложению Terminal/Python, которое показывает macOS, полностью закрой и перезапусти FaraDesk, затем подключись снова.")
        )


class MacInput:
    def __init__(self):
        import Quartz as q
        import ApplicationServices as ax
        self.q=q
        require_macos_permissions(q, ax)
        self.point=q.CGEventGetLocation(q.CGEventCreate(None))
        self.buttons=set()
        self.keys=set()
        self.clicks={}
        # Use the user's configured macOS double-click interval when available.
        try:
            from AppKit import NSEvent
            self.click_interval=float(NSEvent.doubleClickInterval())
        except (ImportError, AttributeError):
            self.click_interval=.5

    def post(self,event):
        if event is None:
            raise RuntimeError(tr("macOS could not create the requested input event.", "macOS не смогла создать запрошенное событие ввода."))
        self.q.CGEventPost(self.q.kCGHIDEventTap,event)

    def move(self,x,y):
        q=self.q
        self.point=(x,y)
        ev,button=q.kCGEventMouseMoved,q.kCGMouseButtonLeft
        if 272 in self.buttons: ev=q.kCGEventLeftMouseDragged
        elif 273 in self.buttons: ev,button=q.kCGEventRightMouseDragged,q.kCGMouseButtonRight
        elif 274 in self.buttons: ev,button=q.kCGEventOtherMouseDragged,q.kCGMouseButtonCenter
        self.post(q.CGEventCreateMouseEvent(None,ev,self.point,button))

    def button(self,code,down):
        q=self.q
        events={
            272:(q.kCGEventLeftMouseDown,q.kCGEventLeftMouseUp,q.kCGMouseButtonLeft),
            273:(q.kCGEventRightMouseDown,q.kCGEventRightMouseUp,q.kCGMouseButtonRight),
            274:(q.kCGEventOtherMouseDown,q.kCGEventOtherMouseUp,q.kCGMouseButtonCenter)}
        d,u,b=events[code]
        event=q.CGEventCreateMouseEvent(None,d if down else u,self.point,b)
        if event is None:
            raise RuntimeError(tr("macOS could not create a mouse event.", "macOS не смогла создать событие мыши."))
        now=time.monotonic()
        point=(self.point[0], self.point[1])
        previous=self.clicks.get(code)
        count=previous[2] if previous else 1
        if down:
            count=1
            if (previous and now-previous[0]<=self.click_interval
                    and abs(point[0]-previous[1][0])<=4
                    and abs(point[1]-previous[1][1])<=4):
                count=min(3,previous[2]+1)
            self.clicks[code]=(now,point,count)
        # macOS apps require the Quartz click-state field for double clicks.
        q.CGEventSetIntegerValueField(event,q.kCGMouseEventClickState,count)
        self.post(event)
        if down:self.buttons.add(code)
        else:self.buttons.discard(code)

    def wheel(self,axis,steps):
        q=self.q
        self.post(q.CGEventCreateScrollWheelEvent(None,q.kCGScrollEventUnitLine,2,
               -steps if axis==0 else 0,-steps if axis==1 else 0))

    def key(self,code,down):
        q=self.q
        if down:self.keys.add(code)
        else:self.keys.discard(code)
        ev=q.CGEventCreateKeyboardEvent(None,mac_key(code),bool(down))
        flags=0
        for keys,mask in (({42,54},q.kCGEventFlagMaskShift),({29,97},q.kCGEventFlagMaskControl),
                          ({56,100},q.kCGEventFlagMaskAlternate),({125,126},q.kCGEventFlagMaskCommand)):
            if self.keys&keys:flags|=mask
        q.CGEventSetFlags(ev,flags)
        self.post(ev)


class Native:
    """One primary monitor, explicit per-session owner approval."""
    def __init__(self,fps,width):
        self.closed=threading.Event()
        self.frame=None
        self.size=(0,0)
        self.fps,self.width=fps,width
        self.error=None
        self.pressed=set()
        self.input_lock=threading.RLock()
    def start(self):
        if sys.platform not in ("win32","darwin"):
            raise RuntimeError(tr("Native adapter is only for macOS or Windows.", "Нативный адаптер предназначен только для macOS или Windows."))
        terminal_consent(self.closed)
        if self.closed.is_set():
            raise RuntimeError(tr("Cancelled", "Отменено"))
        try:
            import mss
            from PIL import Image
        except ImportError as e:
            raise RuntimeError(tr("Install requirements-native.txt in your local virtual environment.", "Установи зависимости из requirements-native.txt в локальном виртуальном окружении.")) from e
        self.mss,self.Image=mss,Image
        self.driver=WindowsInput() if sys.platform=="win32" else MacInput()
        self.worker=threading.Thread(target=self.pump,daemon=True)
        self.worker.start()
        deadline=time.monotonic()+8
        while not self.frame and not self.closed.is_set() and time.monotonic()<deadline:
            self.closed.wait(.05)
        if not self.frame:
            raise RuntimeError(self.error or tr("Native screenshot unavailable.", "Не удалось получить кадр с рабочего стола."))

    def pump(self):
        try:
            with self.mss.mss() as sct:
                select_monitor = getattr(self.driver, "select_monitor", None)
                self.monitor = (select_monitor(sct.monitors) if select_monitor
                                else dict(sct.monitors[1]))
                self.size=(self.monitor["width"],self.monitor["height"])
                w=min(self.width,self.size[0])
                h=max(1,round(w*self.size[1]/self.size[0]))
                while not self.closed.is_set():
                    started=time.monotonic()
                    captured=sct.grab(self.monitor)
                    image=self.Image.frombytes("RGB",captured.size,captured.rgb)
                    if image.size!=(w,h):
                        image=image.resize((w,h),self.Image.Resampling.BILINEAR)
                    if isinstance(self.driver, WindowsInput):
                        from PIL import ImageDraw
                        draw_windows_cursor(image, self.driver.cursor_position(),
                                            self.monitor, ImageDraw)
                    out=io.BytesIO()
                    image.save(out,"JPEG",quality=68)
                    self.frame=out.getvalue()
                    self.closed.wait(max(.005,1/self.fps-(time.monotonic()-started)))
        except Exception as error:
            self.error=str(error)
            self.closed.set()

    def event(self,event):
        with self.input_lock:
            kind,*args=event
            if self.closed.is_set():
                raise RuntimeError(tr("Native session closed", "Нативный сеанс закрыт"))
            if kind=="move":
                x,y=args
                self.driver.move(self.monitor["left"]+x*(self.size[0]-1),
                                 self.monitor["top"]+y*(self.size[1]-1))
            elif kind=="symbol":
                raise ValueError(tr("Use physical keyboard input or the EN/RU typing box.", "Используй физическую клавиатуру или поле ввода EN/RU."))
            elif kind in ("key","button"):
                entry=(kind,args[0])
                if args[1]:
                    self.pressed.add(entry)
                getattr(self.driver,kind)(*args)
                if not args[1]:
                    self.pressed.discard(entry)
            elif kind=="wheel":
                self.driver.wheel(*args)
            else:
                raise ValueError(tr("Unknown input event", "Неизвестное событие ввода"))

    def stop(self):
        self.closed.set()
        with self.input_lock:
            if hasattr(self,"driver"):
                for kind,code in sorted(self.pressed,reverse=True):
                    try:
                        getattr(self.driver,kind)(code,0)
                    except Exception:
                        pass
            self.pressed.clear()

    def dispose(self):
        self.stop()
        if hasattr(self,"worker"):
            self.worker.join(timeout=1)
