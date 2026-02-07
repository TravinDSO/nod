"""USB drive detection with pyudev (Linux) and watchdog (dev mode) fallback."""

import logging
import threading
from typing import Callable, Optional

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class USBMonitor:
    """Monitors for USB drive insertions or new files in a watch folder."""

    def __init__(self, config: NodConfig) -> None:
        self._config = config
        self._callback: Optional[Callable[[str], None]] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._use_pyudev = False

        if not config.dev_mode:
            try:
                import pyudev  # noqa: F401
                self._use_pyudev = True
                logger.info("pyudev available -- monitoring USB block devices")
            except ImportError:
                logger.info("pyudev not available -- using folder-watch fallback")
        else:
            logger.info("Dev mode -- using folder-watch on %s", config.usb_watch_dir)

    def start(self, on_usb_detected: Callable[[str], None]) -> None:
        """Begin monitoring. Calls *on_usb_detected(path)* when media appears."""
        self._callback = on_usb_detected
        self._stop_event.clear()

        if self._use_pyudev:
            self._thread = threading.Thread(
                target=self._pyudev_loop, daemon=True
            )
        else:
            self._thread = threading.Thread(
                target=self._watchdog_loop, daemon=True
            )
        self._thread.start()
        logger.info("USBMonitor started")

    def stop(self) -> None:
        """Stop the monitoring thread."""
        self._stop_event.set()
        if self._use_pyudev:
            pass  # pyudev monitor will exit on next iteration
        else:
            if hasattr(self, "_observer") and self._observer is not None:
                self._observer.stop()
                self._observer.join(timeout=2)
                self._observer = None
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._thread = None
        logger.info("USBMonitor stopped")

    # ------------------------------------------------------------------
    # pyudev monitoring (Linux)
    # ------------------------------------------------------------------

    def _pyudev_loop(self) -> None:
        import subprocess

        import pyudev

        context = pyudev.Context()
        monitor = pyudev.Monitor.from_netlink(context)
        monitor.filter_by(subsystem="block", device_type="partition")
        monitor.start()

        for device in iter(monitor.poll, None):
            if self._stop_event.is_set():
                break
            if device.action != "add":
                continue
            dev_node = device.device_node
            logger.info("USB partition detected: %s", dev_node)
            mount_path = self._try_mount(dev_node)
            if mount_path and self._callback:
                self._callback(mount_path)

    @staticmethod
    def _try_mount(dev_node: str) -> Optional[str]:
        """Attempt to mount *dev_node* via udisksctl and return mount path."""
        import subprocess

        try:
            result = subprocess.run(
                ["udisksctl", "mount", "-b", dev_node, "--no-user-interaction"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                # Output: "Mounted /dev/sda1 at /media/user/USBNAME."
                for part in result.stdout.split(" at "):
                    if len(part) > 1:
                        mount_path = part.rstrip(".\n ")
                path = mount_path
                logger.info("Mounted %s at %s", dev_node, path)
                return path
        except Exception:
            logger.exception("Failed to mount %s", dev_node)
        return None

    # ------------------------------------------------------------------
    # watchdog monitoring (dev mode)
    # ------------------------------------------------------------------

    def _watchdog_loop(self) -> None:
        import os

        from watchdog.events import FileSystemEventHandler
        from watchdog.observers import Observer

        watch_dir = self._config.usb_watch_dir
        os.makedirs(watch_dir, exist_ok=True)

        handler = _FolderHandler(self._callback, watch_dir)
        self._observer = Observer()
        self._observer.schedule(handler, watch_dir, recursive=False)
        self._observer.start()
        logger.info("Watching folder: %s", watch_dir)

        self._stop_event.wait()


class _FolderHandler:
    """watchdog event handler that fires callback when new files appear."""

    def __init__(self, callback: Callable[[str], None], watch_dir: str) -> None:
        self._callback = callback
        self._watch_dir = watch_dir
        self._notified = False

    def dispatch(self, event) -> None:
        if event.is_directory or self._notified:
            return
        # Fire once per batch of new files
        self._notified = True
        logger.info("New file detected in watch folder: %s", event.src_path)
        if self._callback:
            self._callback(self._watch_dir)
        # Reset after a short delay so subsequent drops are detected
        import threading
        threading.Timer(5.0, self._reset).start()

    def _reset(self) -> None:
        self._notified = False
