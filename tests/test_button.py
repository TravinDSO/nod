"""Tests for nod.hardware.button.ButtonHandler."""

import sys
import types
from unittest.mock import MagicMock, patch

from nod.config import NodConfig


def _make_config(dev_mode=True, button_pin=17):
    return NodConfig(dev_mode=dev_mode, button_pin=button_pin)


def _fake_keyboard():
    mod = MagicMock()
    mod.on_press_key = MagicMock()
    mod.on_release_key = MagicMock()
    mod.unhook_all = MagicMock()
    return mod


def _fake_gpiozero(button_instance=None):
    mod = types.ModuleType("gpiozero")
    mod.Button = MagicMock(return_value=button_instance or MagicMock())
    return mod


class TestGpioImportFailure:
    """Keyboard fallback activates when gpiozero is missing."""

    def test_falls_back_to_keyboard(self):
        config = _make_config(dev_mode=False)
        with patch.dict(sys.modules, {"gpiozero": None}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler.__new__(ButtonHandler)
            handler.__init__(config)
        assert handler._use_gpio is False
        assert handler.is_dev_mode is True


class TestDevModeOverride:
    """dev_mode=True forces keyboard even when gpiozero is available."""

    def test_keyboard_mode_when_dev_mode(self):
        with patch.dict(sys.modules, {"gpiozero": _fake_gpiozero()}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(config=_make_config(dev_mode=True))
        assert handler._use_gpio is False
        assert handler.is_dev_mode is True


class TestSetup:
    """setup() stores callbacks and wires the correct input source."""

    def test_stores_callbacks(self):
        kb = _fake_keyboard()
        with patch.dict(sys.modules, {"gpiozero": None, "keyboard": kb}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=True))
            press, release = MagicMock(), MagicMock()
            handler.setup(press, release)
        assert handler._on_press is press
        assert handler._on_release is release

    def test_keyboard_hooks_registered(self):
        kb = _fake_keyboard()
        with patch.dict(sys.modules, {"gpiozero": None, "keyboard": kb}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=True))
            handler.setup(MagicMock(), MagicMock())
        kb.on_press_key.assert_called_once()
        assert kb.on_press_key.call_args[0][0] == "space"
        kb.on_release_key.assert_called_once()
        assert kb.on_release_key.call_args[0][0] == "space"

    def test_gpio_setup_when_available(self):
        mock_btn = MagicMock()
        gz = _fake_gpiozero(mock_btn)
        with patch.dict(sys.modules, {"gpiozero": gz}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=False, button_pin=17))
            press, release = MagicMock(), MagicMock()
            handler.setup(press, release)
        gz.Button.assert_called_once_with(17, pull_up=True)
        assert mock_btn.when_pressed is press
        assert mock_btn.when_released is release


class TestCleanup:
    """cleanup() releases resources without raising."""

    def test_cleanup_keyboard_mode(self):
        kb = _fake_keyboard()
        with patch.dict(sys.modules, {"gpiozero": None, "keyboard": kb}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=True))
            handler.setup(MagicMock(), MagicMock())
            handler.cleanup()
        kb.unhook_all.assert_called_once()

    def test_cleanup_gpio_mode(self):
        mock_btn = MagicMock()
        gz = _fake_gpiozero(mock_btn)
        with patch.dict(sys.modules, {"gpiozero": gz}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=False))
            handler.setup(MagicMock(), MagicMock())
            handler.cleanup()
        mock_btn.close.assert_called_once()
        assert handler._gpio_button is None

    def test_cleanup_without_setup(self):
        kb = _fake_keyboard()
        with patch.dict(sys.modules, {"gpiozero": None, "keyboard": kb}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=True))
            handler.cleanup()  # must not raise


class TestIsDevMode:
    """is_dev_mode property reflects the active mode."""

    def test_true_in_keyboard_mode(self):
        with patch.dict(sys.modules, {"gpiozero": None}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=True))
        assert handler.is_dev_mode is True

    def test_false_in_gpio_mode(self):
        with patch.dict(sys.modules, {"gpiozero": _fake_gpiozero()}):
            from nod.hardware.button import ButtonHandler
            handler = ButtonHandler(_make_config(dev_mode=False))
        assert handler.is_dev_mode is False
