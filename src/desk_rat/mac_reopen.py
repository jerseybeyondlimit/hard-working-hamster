"""Receive Finder's reopen request without treating a menu click as a reopen."""

import objc
from Foundation import NSAppleEventManager, NSObject
from PySide6.QtCore import QTimer

CORE = int.from_bytes(b"aevt")
REOPEN = int.from_bytes(b"rapp")


class HamsterReopenHandler(NSObject):
    @objc.typedSelector(b"v@:@@")
    def reopen_withReplyEvent_(self, event, reply):
        if self.restore:
            QTimer.singleShot(0, self.restore)

    @objc.python_method
    def bind(self, restore):
        self.restore = restore
        NSAppleEventManager.sharedAppleEventManager().setEventHandler_andSelector_forEventClass_andEventID_(
            self, b"reopen:withReplyEvent:", CORE, REOPEN
        )

    @objc.python_method
    def close(self):
        self.restore = None
        NSAppleEventManager.sharedAppleEventManager().removeEventHandlerForEventClass_andEventID_(
            CORE, REOPEN
        )
