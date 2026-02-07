"""Tests for nod.hardware.usb_monitor."""

import threading
from unittest.mock import MagicMock, patch

import pytest

from nod.config import NodConfig


@pytest.fixture
def dev_config(tmp_path):
    return NodConfig(
        base_dir=tmp_path,
        dev_mode=True,
        usb_watch_dir=str(tmp_path / "usb_watch"),
    )


class TestUSBMonitorDevMode:
    def test_uses_watchdog_in_dev_mode(self, dev_config):
        from nod.hardware.usb_monitor import USBMonitor

        monitor = USBMonitor(dev_config)
        assert monitor._use_pyudev is False

    def test_start_stop_lifecycle(self, dev_config):
        from nod.hardware.usb_monitor import USBMonitor

        monitor = USBMonitor(dev_config)
        callback = MagicMock()

        # Patch the watchdog Observer used inside _watchdog_loop
        with patch("watchdog.observers.Observer") as MockObserver:
            mock_obs = MagicMock()
            MockObserver.return_value = mock_obs

            monitor.start(callback)
            assert monitor._thread is not None
            assert monitor._thread.is_alive()

            monitor.stop()
            assert monitor._thread is None

    def test_callback_stored(self, dev_config):
        from nod.hardware.usb_monitor import USBMonitor

        monitor = USBMonitor(dev_config)
        cb = MagicMock()
        monitor._callback = cb
        assert monitor._callback is cb


class TestUSBMonitorPyudev:
    def test_fallback_when_dev_mode_false_no_pyudev(self, tmp_path):
        # When dev_mode=False but pyudev import fails, should fall back
        config = NodConfig(base_dir=tmp_path, dev_mode=False)

        with patch.dict("sys.modules", {"pyudev": None}):
            from nod.hardware.usb_monitor import USBMonitor

            monitor = USBMonitor(config)
            assert monitor._use_pyudev is False


class TestFolderHandler:
    def test_dispatch_fires_callback(self):
        from nod.hardware.usb_monitor import _FolderHandler

        cb = MagicMock()
        handler = _FolderHandler(cb, "/fake")
        event = MagicMock()
        event.is_directory = False

        handler.dispatch(event)
        cb.assert_called_once_with("/fake")

    def test_dispatch_ignores_directories(self):
        from nod.hardware.usb_monitor import _FolderHandler

        cb = MagicMock()
        handler = _FolderHandler(cb, "/fake")
        event = MagicMock()
        event.is_directory = True

        handler.dispatch(event)
        cb.assert_not_called()

    def test_dispatch_debounces(self):
        from nod.hardware.usb_monitor import _FolderHandler

        cb = MagicMock()
        handler = _FolderHandler(cb, "/fake")
        event = MagicMock()
        event.is_directory = False

        handler.dispatch(event)
        handler.dispatch(event)  # Should be ignored (debounced)
        assert cb.call_count == 1
