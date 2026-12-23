"""Experimental native desktop adapters for Windows and macOS.

Only the interactive user may start a capture/input session in their own console.
No service installation, elevated execution, clipboard access, or OS permission bypass.
"""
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
    raise ValueError("Unsupported Windows key")

def mac_key(code):
    if code not in MAC_KEYS:
        raise ValueError("Unsupported macOS key")
    return MAC_KEYS[code]


def terminal_consent(closed):
    if not sys.stdin.isatty():
        raise RuntimeError("Run FaraDesk from your interactive local terminal.")
    while not closed.is_set():
        if CONSENT_LOCK.acquire(timeout=.15):
            break
    else:
        raise RuntimeError("Cancelled")
    try:
        if closed.is_set():
            raise RuntimeError("Cancelled")
        # Discard stale responses before asking for fresh, local approval.
        if sys.platform=="win32":
            import msvcrt
            while msvcrt.kbhit(): msvcrt.getwch()
        else:
            import termios
            termios.tcflush(sys.stdin.fileno(),termios.TCIFLUSH)
        print("\nBrowser requests screen viewing + input. Approve only your own request.", flush=True)
        print("Press Y to approve (then Enter on macOS), or N to deny. 60 seconds.", flush=True)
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
                    print("Approved. Keep this terminal open; Ctrl+C stops the server.",flush=True)
                    return
                if value.strip():
                    break
        raise RuntimeError("Permission denied, cancelled, or expired.")
    finally:
        CONSENT_LOCK.release()


class WindowsInput:
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w
        self.c, self.u = c, c.WinDLL("user32", use_last_error=True)
        try:
            self.u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
        except AttributeError:
            self.u.SetProcessDPIAware()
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
            raise OSError("Windows rejected input (secure or elevated desktop may be inaccessible).")

    def move(self,x,y):
        if not self.u.SetCursorPos(round(x), round(y)):
            raise OSError("Windows rejected pointer position")

    def button(self,code,down):
        d,u={272:(2,4),273:(8,16),274:(32,64)}[code]
        self.send(0,self.Mouse(0,0,0,d if down else u,0,0))

    def wheel(self,axis,steps):
        delta=(-steps if axis==0 else steps)*120
        self.send(0,self.Mouse(0,0,delta & 0xffffffff,0x800 if axis==0 else 0x1000,0,0))

    def key(self,code,down):
        scan,extended=win_scan(code)
        self.send(1,self.Key(0,scan,8|(1 if extended else 0)|(0 if down else 2),0,0))


class MacInput:
    def __init__(self):
        import Quartz as q
        from ApplicationServices import AXIsProcessTrusted
        self.q=q
        if not q.CGPreflightScreenCaptureAccess():
            raise RuntimeError("Enable Screen Recording for the terminal/Python in macOS Privacy & Security, then relaunch.")
        if not AXIsProcessTrusted():
            raise RuntimeError("Enable Accessibility for the terminal/Python in macOS Privacy & Security, then relaunch.")
        self.point=q.CGEventGetLocation(q.CGEventCreate(None))
        self.buttons=set()
        self.keys=set()

    def post(self,event):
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
        self.post(q.CGEventCreateMouseEvent(None,d if down else u,self.point,b))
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
            raise RuntimeError("Native adapter is only for macOS or Windows.")
        terminal_consent(self.closed)
        if self.closed.is_set():
            raise RuntimeError("Cancelled")
        try:
            import mss
            from PIL import Image
        except ImportError as e:
            raise RuntimeError("Install requirements-native.txt in your local virtual environment.") from e
        self.mss,self.Image=mss,Image
        self.driver=WindowsInput() if sys.platform=="win32" else MacInput()
        self.worker=threading.Thread(target=self.pump,daemon=True)
        self.worker.start()
        deadline=time.monotonic()+8
        while not self.frame and not self.closed.is_set() and time.monotonic()<deadline:
            self.closed.wait(.05)
        if not self.frame:
            raise RuntimeError(self.error or "Native screenshot unavailable.")

    def pump(self):
        try:
            with self.mss.mss() as sct:
                self.monitor=dict(sct.monitors[1])
                self.size=(self.monitor["width"],self.monitor["height"])
                w=min(self.width,self.size[0])
                h=max(1,round(w*self.size[1]/self.size[0]))
                while not self.closed.is_set():
                    started=time.monotonic()
                    captured=sct.grab(self.monitor)
                    image=self.Image.frombytes("RGB",captured.size,captured.rgb)
                    if image.size!=(w,h):
                        image=image.resize((w,h),self.Image.Resampling.BILINEAR)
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
                raise RuntimeError("Native session closed")
            if kind=="move":
                x,y=args
                self.driver.move(self.monitor["left"]+x*(self.size[0]-1),
                                 self.monitor["top"]+y*(self.size[1]-1))
            elif kind=="symbol":
                raise ValueError("Use physical keyboard input or the EN/RU typing box.")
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
                raise ValueError("Unknown input event")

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
