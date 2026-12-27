"""Exercise our own Cocoa menu and Carbon events. No event is posted to the desktop."""

import ctypes as c
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import AppKit
from PySide6.QtCore import QEventLoop, QPoint, QTimer
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from desk_rat import shortcuts, window
from desk_rat.settings import DEFAULT_SHORTCUT


def pump(ms=200):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def buttons(view):
    if view is None:
        return
    if view.isKindOfClass_(AppKit.NSStatusBarButton):
        yield view
    for child in view.subviews():
        yield from buttons(child)


def restore_from_menu(pet):
    # Inspect only windows in this test process. Let Cocoa actually open Qt's
    # native menu, then invoke its item while the menu's tracking loop is live.
    found = [button for win in AppKit.NSApp.windows() for button in buttons(win.contentView())]
    assert len(found) == 1
    button = found[0]
    assert button.isEnabled() and not button.isHidden() and button.window().isVisible()
    assert button.image().isTemplate() and pet.recovery.tray_ready()
    menus, actions = [], []

    def choose(timer):
        if menus:
            menu = menus[0]
            try:
                if not pet.isVisible() and menu.itemAtIndex_(0).title() == "显示小鼠":
                    actions.append("restore")
                    menu.performActionForItemAtIndex_(0)
            finally:
                menu.cancelTracking()

    center = AppKit.NSNotificationCenter.defaultCenter()
    observer = center.addObserverForName_object_queue_usingBlock_(
        AppKit.NSMenuDidBeginTrackingNotification, None, None, lambda note: menus.append(note.object())
    )
    timer = AppKit.NSTimer.timerWithTimeInterval_repeats_block_(0.35, False, choose)
    AppKit.NSRunLoop.currentRunLoop().addTimer_forMode_(timer, AppKit.NSEventTrackingRunLoopMode)
    try:
        button.performClick_(None)
    finally:
        center.removeObserver_(observer)
        timer.invalidate()
    pump()
    assert actions == ["restore"] and pet.isVisible() and pet.ticker.isActive()


def carbon_event(binding, kind):
    # Deliver a hotkey ID to this process's Carbon dispatcher. Never synthesize
    # keystrokes, use an event tap, or send anything to another application.
    api = binding.api
    ptr, u32 = c.c_void_p, c.c_uint32
    api.CreateEvent.argtypes = [ptr, u32, u32, c.c_double, u32, ptr]
    api.SetEventParameter.argtypes = [ptr, u32, u32, c.c_size_t, ptr]
    api.SendEventToEventTarget.argtypes = [ptr, ptr]
    api.ReleaseEvent.argtypes = [ptr]
    api.ReleaseEvent.restype = None
    event = ptr()
    assert api.CreateEvent(None, int.from_bytes(b"keyb"), kind, 0, 0, c.byref(event)) == 0
    token = binding.identifier
    try:
        assert (
            api.SetEventParameter(
                event, int.from_bytes(b"----"), int.from_bytes(b"hkid"), c.sizeof(token), c.byref(token)
            )
            == 0
        )
        assert api.SendEventToEventTarget(event, api.GetApplicationEventTarget()) == 0
    finally:
        api.ReleaseEvent(event)
    pump()


def check(pet):
    pet.enable_recovery()
    pet.show()
    pump(850)
    assert pet.recovery.reopen and pet.recovery.binding
    assert not pet.source.active and pet.recovery.tray_ready()
    pet.request_hide()
    pump()
    guide = pet.recovery.dialog
    assert guide and guide.isVisible() and "显示小鼠" in guide.informativeText()
    next(b for b in guide.buttons() if b.text() == "暂时隐藏").click()
    pump()
    assert not pet.isVisible() and not pet.ticker.isActive() and not pet.source.active
    restore_from_menu(pet)
    print("Cocoa status button, native Show action and animation restart passed.", flush=True)
    pet.request_hide()
    assert not pet.isVisible() and not pet.ticker.isActive()
    binding = pet.recovery.binding
    carbon_event(binding, 5)
    assert pet.isVisible() and pet.ticker.isActive()
    carbon_event(binding, 5)
    assert pet.isVisible(), "auto-repeat toggled the pet"
    carbon_event(binding, 6)
    carbon_event(binding, 5)
    assert not pet.isVisible() and not pet.ticker.isActive()
    carbon_event(binding, 6)
    assert not pet.source.active and not pet.path.exists()
    print("Carbon registration, local hotkey delivery and repeat suppression passed.", flush=True)


def run():
    app = QApplication([])
    assert app.platformName() == "cocoa"
    app.setQuitOnLastWindowClosed(False)
    AppKit.NSApp.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
    with TemporaryDirectory() as tmp, patch.object(window, "QCursor") as cursor:
        cursor.pos.return_value = QPoint(-10000, -10000)
        pet = window.PetWindow(Path(tmp) / "unused.json", quiet=True)
        try:
            check(pet)
        finally:
            pet.close()
        assert not pet.path.exists()
        rebound = shortcuts.register("mac", DEFAULT_SHORTCUT, lambda: None)
        assert rebound
        rebound.close()
        print("Shortcut release and isolation passed.")


if __name__ == "__main__":
    run()
