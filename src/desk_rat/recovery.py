"""Ways back to a temporarily hidden pet, independent of activity monitoring."""

import sys

from PySide6.QtCore import QObject, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
)

from . import APP_NAME, shortcuts
from .settings import DEFAULT_SHORTCUT, SHORTCUT_KEYS, SHORTCUT_MODIFIERS


def status_icon():
    """A monochrome, transparent template for both appearances of the macOS menu bar."""
    icon = QIcon()
    for scale in (1, 2, 3):
        image = QPixmap(18 * scale, 18 * scale)
        image.setDevicePixelRatio(scale)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(Qt.GlobalColor.black)
        for x in (0.8, 10.8):
            painter.drawEllipse(QRectF(x, 1.5, 6.4, 6.4))
        painter.drawRoundedRect(QRectF(0.5, 3.4, 17, 13), 6.5, 6.5)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        for x in (4, 12):
            painter.drawEllipse(QRectF(x, 7.4, 2.1, 2.6))
        painter.drawRoundedRect(QRectF(7.3, 10.3, 3.4, 2), 1, 1)
        painter.drawRoundedRect(QRectF(8.35, 11.7, 1.3, 2.6), 0.6, 0.6)
        painter.end()
        icon.addPixmap(image)
    icon.setIsMask(True)
    return icon


def shortcut_text(chord):
    if not chord:
        return "已关闭"
    if sys.platform != "darwin":
        return chord
    symbols = {"Ctrl": "⌃", "Alt": "⌥", "Cmd": "⌘", "Shift": "⇧"}
    return "".join(symbols.get(part, part) for part in chord.split("+"))


class ShortcutDialog(QDialog):
    def __init__(self, recovery):
        super().__init__(recovery.pet)
        self.recovery = recovery
        self.setWindowTitle("显示 / 隐藏快捷键")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)
        layout.addWidget(QLabel("选择全局快捷键。在其他应用中也能显示或隐藏小鼠。"))
        row = QHBoxLayout()
        self.modifiers = QComboBox()
        self.modifiers.setAccessibleName("组合键")
        for prefix in SHORTCUT_MODIFIERS:
            self.modifiers.addItem(shortcut_text(prefix), prefix)
        self.modifiers.addItem("关闭快捷键", "")
        self.key = QComboBox()
        self.key.setAccessibleName("字母或数字")
        self.key.addItems(list(SHORTCUT_KEYS))
        row.addWidget(self.modifiers, 2)
        row.addWidget(self.key, 1)
        layout.addLayout(row)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        buttons = QDialogButtonBox()
        buttons.addButton("恢复默认", QDialogButtonBox.ButtonRole.ResetRole).clicked.connect(
            lambda: self.select(DEFAULT_SHORTCUT)
        )
        buttons.addButton("取消", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("保存", QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.save)
        layout.addWidget(buttons)
        self.modifiers.currentIndexChanged.connect(self.refresh)
        self.key.currentIndexChanged.connect(self.refresh)
        self.select(recovery.pet.prefs.shortcut)
        if recovery.unavailable:
            self.note.setText("当前组合不可用，请换一个组合或关闭快捷键。")

    def select(self, chord):
        prefix, _, key = chord.rpartition("+")
        self.modifiers.setCurrentIndex(self.modifiers.findData(prefix))
        self.key.setCurrentText(key or "H")
        self.refresh()

    def refresh(self):
        enabled = bool(self.modifiers.currentData())
        self.key.setEnabled(enabled)
        self.note.setText("只向系统注册所选组合键。" if enabled else "关闭后仍可重新打开应用来显示小鼠。")

    def save(self):
        prefix = self.modifiers.currentData()
        if self.recovery.change_shortcut(f"{prefix}+{self.key.currentText()}" if prefix else ""):
            self.accept()
        else:
            self.note.setText("组合键被占用或系统不支持。设置未更改，请换一个组合。")


class Recovery(QObject):
    activated = Signal()

    def __init__(self, pet):
        super().__init__(pet)
        self.pet = pet
        self.dialog = None
        self.reopen = None
        self.activated.connect(self.toggle, Qt.ConnectionType.QueuedConnection)
        self.binding = shortcuts.register(pet.kind, pet.prefs.shortcut, self.activated.emit)
        if pet.kind == "mac":
            # AppKit installs its own handlers while finishing application launch.
            QTimer.singleShot(0, self.bind_reopen)

    def bind_reopen(self):
        if not self.pet.quit_started:
            from .mac_reopen import HamsterReopenHandler

            self.reopen = HamsterReopenHandler.alloc().init()
            self.reopen.bind(self.pet.restore_visibility)

    @property
    def unavailable(self):
        return bool(self.pet.prefs.shortcut and not self.binding)

    def change_shortcut(self, chord):
        if chord == self.pet.prefs.shortcut and not self.unavailable:
            return True
        replacement = shortcuts.register(self.pet.kind, chord, self.activated.emit) if chord else None
        if chord and replacement is None:
            return False
        if self.binding:
            self.binding.close()
        self.binding = replacement
        self.pet.prefs.shortcut = chord
        self.pet.remember()
        return True

    def present(self, dialog):
        self.dialog = dialog
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.finished.connect(self.dialog_closed)
        dialog.open()
        dialog.raise_()
        dialog.activateWindow()

    def dialog_closed(self):
        self.dialog = None

    def configure(self):
        if self.dialog:
            self.dialog.raise_()
        else:
            self.present(ShortcutDialog(self))

    def toggle(self):
        if self.pet.quit_started or self.dialog or QApplication.activeModalWidget():
            return
        if self.pet.isVisible():
            self.request_hide()
        else:
            self.pet.restore_visibility()

    def tray_ready(self):
        tray = self.pet.tray
        if tray is None:
            return False
        if not tray.isVisible():
            tray.show()
        if not tray.isVisible() or tray.icon().isNull():
            return False
        if self.pet.kind == "mac":
            rect = tray.geometry()
            return not rect.isEmpty() and any(
                screen.geometry().contains(rect.center()) for screen in QApplication.screens()
            )
        return True

    def request_hide(self):
        pet = self.pet
        if self.dialog or pet.quit_started or not pet.isVisible():
            return
        tray_ok = self.tray_ready()
        if pet.prefs.hide_tip_seen and (tray_ok or self.binding):
            pet.hide()
            return
        lines = []
        if tray_ok:
            where = "菜单栏的小鼠图标" if pet.kind == "mac" else "系统托盘中的小鼠图标"
            lines.append(f"点击{where}，选择「显示小鼠」。")
        else:
            lines.append("暂未检测到可用的菜单栏或托盘图标。")
        if pet.kind == "mac" and getattr(sys, "frozen", False):
            lines.append(f"在访达中双击正在使用的 {APP_NAME}.app。")
        else:
            lines.append("重新启动同一应用，唤回正在运行的小鼠。")
        if self.binding:
            lines.append(f"按快捷键 {shortcut_text(pet.prefs.shortcut)}。")
        elif self.unavailable and pet.kind in ("mac", "windows", "x11"):
            lines.append("当前快捷键不可用，可在小鼠菜单里更改。")
        box = QMessageBox(pet)
        box.setWindowTitle(APP_NAME)
        box.setText("暂时隐藏后，怎样找回小鼠？")
        box.setInformativeText("\n\n".join(lines))
        confirm = box.addButton("暂时隐藏", QMessageBox.ButtonRole.AcceptRole)
        cancel = box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)

        def finish():
            if box.clickedButton() == confirm and not pet.quit_started:
                pet.prefs.hide_tip_seen = True
                pet.remember()
                pet.hide()

        box.finished.connect(finish)
        self.present(box)

    def close(self):
        if self.reopen:
            self.reopen.close()
            self.reopen = None
        if self.dialog:
            self.dialog.reject()
        if self.binding:
            self.binding.close()
            self.binding = None
