"""All OS registration and activity sources are replaced by test doubles."""

import ctypes
import json
from ctypes.wintypes import MSG
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QMenu

from desk_rat import inputs, shortcuts
from desk_rat.recovery import Recovery, shortcut_text, status_icon
from desk_rat.settings import DEFAULT_SHORTCUT, SHORTCUT_MODIFIERS, Preferences
from desk_rat.window import PetWindow


class Stub(inputs.Source):
    def start(self):
        self.active = True


@pytest.fixture
def pet(qt, tmp_path, monkeypatch):
    monkeypatch.setattr(inputs, "session_type", lambda: "x11")
    monkeypatch.setattr(inputs, "create_source", lambda w, kind: Stub(w))
    monkeypatch.setattr(shortcuts, "register", Mock(return_value=Mock()))
    w = PetWindow(tmp_path / "test.json")
    w.recovery = Recovery(w)
    w.show()
    qt.processEvents()
    yield w
    w.close()
    w.deleteLater()
    qt.processEvents()


def respond(pet, label):
    guide = pet.recovery.dialog
    next(button for button in guide.buttons() if button.text() == label).click()


def test_first_hide_cancel_confirm_then_shortcut_restores_without_labels(pet, qt):
    assert pet.source.set_labels(True)
    pet.tap("A")
    pet.request_hide()
    dialog = pet.recovery.dialog
    assert dialog.defaultButton().text() == "取消"
    assert shortcut_text(DEFAULT_SHORTCUT) in dialog.informativeText()
    assert "暂未检测到" in dialog.informativeText()
    respond(pet, "取消")
    assert pet.isVisible() and not pet.prefs.hide_tip_seen
    pet.request_hide()
    respond(pet, "暂时隐藏")
    assert not pet.isVisible() and not pet.ticker.isActive() and not pet.source.active
    assert not pet.source.labels and not pet.anim._caption
    assert Preferences.read(pet.path).hide_tip_seen
    callback = shortcuts.register.call_args.args[2]
    callback()
    qt.processEvents()
    assert pet.isVisible() and pet.ticker.isActive() and pet.source.active and not pet.source.labels
    callback()
    qt.processEvents()
    assert not pet.isVisible() and pet.recovery.dialog is None


def test_paused_pet_stays_paused_and_returns_on_screen(pet, qt):
    pet.toggle_sync(enable=False)
    pet.prefs.hide_tip_seen = True
    pet.request_hide()
    pet.move(40000, 40000)
    pet.restore_visibility()
    assert pet.isVisible() and not pet.source.active and not pet.prefs.sync
    assert any(s.availableGeometry().contains(pet.geometry()) for s in qt.screens())
    pet.shutdown()
    pet.hide()
    pet.restore_visibility()
    assert not pet.isVisible()


def test_failed_rebind_keeps_old_shortcut_and_disabling_releases_it(pet):
    old = pet.recovery.binding
    new = SHORTCUT_MODIFIERS[0] + "+B"
    shortcuts.register.return_value = None
    pet.recovery.configure()
    dialog = pet.recovery.dialog
    dialog.select(new)
    dialog.save()
    assert dialog.isVisible() and "未更改" in dialog.note.text()
    assert pet.recovery.binding is old and pet.prefs.shortcut == DEFAULT_SHORTCUT
    old.close.assert_not_called()
    replacement = Mock()
    shortcuts.register.return_value = replacement
    dialog.save()
    old.close.assert_called_once()
    assert pet.recovery.binding is replacement and Preferences.read(pet.path).shortcut == new
    assert pet.recovery.change_shortcut("")
    replacement.close.assert_called_once()
    assert not pet.recovery.binding and Preferences.read(pet.path).shortcut == ""
    assert not pet.recovery.unavailable
    pet.request_hide()
    assert "按快捷键" not in pet.recovery.dialog.informativeText()


def test_unavailable_shortcut_never_advertised_as_working_and_can_retry(pet):
    pet.recovery.binding = None
    assert pet.recovery.unavailable
    menu = QMenu(pet)
    pet.fill_menu(menu)
    assert any("不可用" in a.text() for a in menu.actions())
    pet.request_hide()
    assert "快捷键不可用" in pet.recovery.dialog.informativeText()
    respond(pet, "暂时隐藏")
    pet.restore_visibility()
    pet.request_hide()
    assert pet.recovery.dialog and pet.isVisible()
    respond(pet, "取消")
    assert pet.recovery.change_shortcut(DEFAULT_SHORTCUT)
    assert not pet.recovery.unavailable


def test_queued_shortcut_while_settings_open_or_quitting_does_nothing(pet, qt):
    binding = pet.recovery.binding
    callback = shortcuts.register.call_args.args[2]
    pet.recovery.configure()
    callback()
    qt.processEvents()
    assert pet.isVisible() and pet.recovery.dialog
    pet.recovery.dialog.reject()
    callback()
    pet.shutdown()
    qt.processEvents()
    assert not pet.recovery.dialog and not pet.ticker.isActive()
    binding.close.assert_called_once()


def test_mac_template_survives_art_changes_and_missing_tray_is_detected(pet, qt):
    icon = status_icon()
    assert icon.isMask() and not icon.isNull()
    image = icon.pixmap(18, 18).toImage()
    assert not image.pixelColor(0, 0).alpha()
    assert image.pixelColor(image.width() // 2, image.height() // 3).alpha() == 255
    pet.kind = "mac"
    pet.tray = Mock()
    pet.tray_menu = QMenu(pet)
    pet.tray.icon.return_value = icon
    pet.tray.geometry.return_value = QRect()
    assert not pet.recovery.tray_ready()
    pet.tray.geometry.return_value = QRect(40000, 40000, 22, 22)
    assert not pet.recovery.tray_ready()
    pet.tray.geometry.return_value = qt.primaryScreen().geometry()
    pet.tray.isVisible.side_effect = [False, True]
    assert pet.recovery.tray_ready()
    pet.tray.show.assert_called_once()
    pet.set_art_style("classic")
    pet.tray.setIcon.assert_not_called()


@pytest.mark.parametrize("value", [None, 123, True, [], {}, "H", "Ctrl+A", "Ctrl+Alt+!", "Ctrl+Alt+HI"])
def test_unrecognized_preferences_do_not_become_shortcuts(tmp_path, value):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"shortcut": value, "hide_tip_seen": 1, "width": 456}))
    assert Preferences.read(path) == Preferences(width=456)


def test_demo_and_self_test_do_not_create_recovery(qt, tmp_path, monkeypatch):
    register = Mock()
    monkeypatch.setattr(shortcuts, "register", register)
    for options in ({"demo": True}, {"quiet": True}):
        pet = PetWindow(tmp_path / "unused.json", **options)
        pet.show()
        assert not pet.tray and not pet.recovery and not pet.source.active
        pet.close()
        assert not pet.path.exists()
    register.assert_not_called()


def test_wayland_does_not_attempt_x11_grabs(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(shortcuts, "XShortcut", fake)
    assert shortcuts.register("wayland", DEFAULT_SHORTCUT, Mock()) is None
    assert shortcuts.register("x11", "untrusted", Mock()) is None
    assert shortcuts.register("x11", "", Mock()) is None
    fake.assert_not_called()


@pytest.mark.parametrize("kind", [b"windows_dispatcher_MSG", b"windows_generic_MSG"])
def test_windows_consumes_only_its_own_registered_message(qt, monkeypatch, kind):
    user = Mock()
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(user32=user), raising=False)
    callback = Mock()
    binding = shortcuts.register("windows", "Ctrl+Alt+Shift+H", callback)
    user.RegisterHotKey.assert_called_once_with(None, binding.identifier, 0x4007, ord("H"))
    try:
        msg = MSG()
        msg.message = 0x0312
        msg.wParam = binding.identifier
        addr = ctypes.addressof(msg)
        assert not binding.nativeEventFilter(b"unrelated", addr)
        assert not binding.nativeEventFilter(kind, 0)
        msg.hWnd = 1
        assert not binding.nativeEventFilter(kind, addr)
        msg.hWnd = None
        msg.wParam += 1
        assert not binding.nativeEventFilter(kind, addr)
        callback.assert_not_called()
        msg.wParam = binding.identifier
        assert binding.nativeEventFilter(kind, addr)
        callback.assert_called_once()
    finally:
        binding.close()
    user.UnregisterHotKey.assert_called_once_with(None, binding.identifier)
