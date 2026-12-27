"""Register a single OS shortcut. No keyboard hook, event tap, or text capture."""

import ctypes as c
from itertools import count

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QSocketNotifier

from .settings import valid_shortcut

_ids = count(0x4800)


def register(kind, shortcut, trigger):
    if not shortcut or not valid_shortcut(shortcut):
        return None
    factory = {"mac": MacShortcut, "windows": WindowsShortcut, "x11": XShortcut}.get(kind)
    if factory is None:
        return None
    *modifiers, key = shortcut.split("+")
    try:
        return factory(modifiers, key, trigger)
    except (AttributeError, ImportError, OSError, RuntimeError, ValueError):
        return None


class Pair(c.Structure):
    """Two UInt32 values, as used by Carbon's EventTypeSpec and EventHotKeyID."""

    _fields_ = [("signature", c.c_uint32), ("number", c.c_uint32)]


class MacShortcut:
    def __init__(self, modifiers, key, trigger):
        from .inputs.mac import KEYS

        # Use the main keyboard, never a numeric keypad alias.
        code = next(n for n, name in KEYS.items() if name == key)
        flags = {"Ctrl": 1 << 12, "Alt": 1 << 11, "Shift": 1 << 9, "Cmd": 1 << 8}
        mask = sum(flags[m] for m in modifiers)
        self.api = api = c.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
        ptr, u32, status = c.c_void_p, c.c_uint32, c.c_int32
        callback = c.CFUNCTYPE(status, ptr, ptr, ptr)
        api.GetApplicationEventTarget.argtypes = []
        api.GetApplicationEventTarget.restype = ptr
        api.GetEventParameter.argtypes = [ptr, u32, u32, ptr, c.c_size_t, ptr, ptr]
        api.GetEventParameter.restype = status
        api.GetEventKind.argtypes = [ptr]
        api.GetEventKind.restype = u32
        api.InstallEventHandler.argtypes = [ptr, callback, u32, ptr, ptr, ptr]
        api.InstallEventHandler.restype = status
        api.RegisterEventHotKey.argtypes = [u32, u32, Pair, ptr, u32, ptr]
        api.RegisterEventHotKey.restype = status
        api.UnregisterEventHotKey.argtypes = api.RemoveEventHandler.argtypes = [ptr]
        api.UnregisterEventHotKey.restype = api.RemoveEventHandler.restype = status
        self.identifier = Pair(int.from_bytes(b"HWHs"), next(_ids))
        self.handler, self.hotkey = ptr(), ptr()
        self.down = False

        @callback
        def receive(_, event, __):
            token = Pair()
            result = api.GetEventParameter(
                event,
                int.from_bytes(b"----"),
                int.from_bytes(b"hkid"),
                None,
                c.sizeof(token),
                None,
                c.byref(token),
            )
            if result or bytes(token) != bytes(self.identifier):
                return -9874  # eventNotHandledErr
            pressed = api.GetEventKind(event) == 5
            if pressed and not self.down:
                trigger()
            self.down = pressed
            return 0

        self.callback = receive
        target = api.GetApplicationEventTarget()
        events = (Pair * 2)(*(Pair(int.from_bytes(b"keyb"), n) for n in (5, 6)))
        if api.InstallEventHandler(target, receive, len(events), events, None, c.byref(self.handler)):
            raise OSError("Hotkey handler unavailable")
        if api.RegisterEventHotKey(code, mask, self.identifier, target, 1, c.byref(self.hotkey)):
            api.RemoveEventHandler(self.handler)
            raise OSError("Hotkey unavailable")

    def close(self):
        self.api.UnregisterEventHotKey(self.hotkey)
        self.api.RemoveEventHandler(self.handler)


class WindowsShortcut(QAbstractNativeEventFilter):
    def __init__(self, modifiers, key, trigger):
        super().__init__()
        flags = {"Ctrl": 2, "Alt": 1, "Shift": 4}
        mask = 0x4000 | sum(flags[m] for m in modifiers)  # MOD_NOREPEAT
        self.identifier = next(_ids)
        self.trigger = trigger
        if not c.windll.user32.RegisterHotKey(None, self.identifier, mask, ord(key)):
            raise OSError("Hotkey unavailable")
        QCoreApplication.instance().installNativeEventFilter(self)

    def nativeEventFilter(self, event_type, message):
        from ctypes.wintypes import MSG

        if (
            message is None
            or not int(message)
            or bytes(event_type) not in (b"windows_generic_MSG", b"windows_dispatcher_MSG")
        ):
            return False
        msg = MSG.from_address(int(message))
        if not msg.hWnd and msg.message == 0x0312 and msg.wParam == self.identifier:  # WM_HOTKEY
            self.trigger()
            return True
        return False

    def close(self):
        QCoreApplication.instance().removeNativeEventFilter(self)
        c.windll.user32.UnregisterHotKey(None, self.identifier)


class XShortcut:
    """Passive grabs of the requested chord on native X11 only, including lock variants."""

    def __init__(self, modifiers, key, trigger):
        from Xlib import X, display, error

        self.display = None
        try:
            self.display = display.Display()
            root = self.display.screen().root
            code = self.display.keysym_to_keycode(ord(key.lower()))
            if not code:  # 0 is AnyKey.
                raise OSError("No keycode")
            flags = {"Ctrl": X.ControlMask, "Alt": X.Mod1Mask, "Shift": X.ShiftMask}
            mask = sum(flags[m] for m in modifiers)
            failures = error.CatchError()
            for lock in (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask):
                root.grab_key(code, mask | lock, False, X.GrabModeAsync, X.GrabModeAsync, onerror=failures)
            self.display.sync()
            if failures.get_error():
                raise OSError("Hotkey unavailable")
        except (error.XError, error.DisplayError, OSError) as exc:
            if self.display:
                self.display.close()
            raise OSError("X11 shortcut unavailable") from exc
        self.code, self.trigger = code, trigger
        self.last_release = None
        self.down = False
        self.notifier = QSocketNotifier(self.display.fileno(), QSocketNotifier.Type.Read)
        self.notifier.activated.connect(self.dispatch)

    def dispatch(self):
        from Xlib import X

        while self.display.pending_events():
            event = self.display.next_event()
            if event.type not in (X.KeyPress, X.KeyRelease) or event.detail != self.code:
                continue
            if event.type == X.KeyRelease:
                self.down = False
                self.last_release = event.time
            else:
                # X11 may send a release/press pair with the same timestamp on repeat.
                if not self.down and event.time != self.last_release:
                    self.trigger()
                self.down = True

    def close(self):
        self.notifier.setEnabled(False)
        self.notifier.deleteLater()
        self.display.close()
