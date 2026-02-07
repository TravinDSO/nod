"""Push-to-talk button handler with GPIO and keyboard fallback."""

import logging
from typing import Callable, Optional

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class ButtonHandler:
    """Manages a physical GPIO button or a keyboard space-bar fallback.

    On a Raspberry Pi with *gpiozero* available and ``dev_mode`` disabled,
    the handler wires a momentary push-button connected to
    ``config.button_pin``.  In every other situation (missing *gpiozero*,
    ``dev_mode=True``, or non-Linux platform) it falls back to the
    ``keyboard`` library and uses the space bar as a push-to-talk key.
    """

    def __init__(self, config: NodConfig) -> None:
        self._config = config
        self._use_gpio: bool = False
        self._on_press: Optional[Callable] = None
        self._on_release: Optional[Callable] = None
        self._gpio_button = None  # gpiozero.Button instance, if any

        if config.dev_mode:
            logger.info("Dev mode enabled -- using keyboard fallback")
            self._use_gpio = False
        else:
            try:
                import gpiozero  # noqa: F401
                self._use_gpio = True
                logger.info("gpiozero available -- using GPIO button on pin %s", config.button_pin)
            except ImportError:
                self._use_gpio = False
                logger.info("gpiozero not available -- using keyboard fallback")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def setup(self, on_press: Callable, on_release: Callable) -> None:
        """Register press/release callbacks and wire the input source."""
        self._on_press = on_press
        self._on_release = on_release

        if self._use_gpio:
            self._setup_gpio(on_press, on_release)
        else:
            self._setup_keyboard(on_press, on_release)

    def cleanup(self) -> None:
        """Release hardware resources gracefully."""
        if self._use_gpio:
            self._cleanup_gpio()
        else:
            self._cleanup_keyboard()
        logger.info("ButtonHandler cleaned up")

    @property
    def is_dev_mode(self) -> bool:
        """Return True when the keyboard fallback is active."""
        return not self._use_gpio

    # ------------------------------------------------------------------
    # GPIO helpers
    # ------------------------------------------------------------------

    def _setup_gpio(self, on_press: Callable, on_release: Callable) -> None:
        import gpiozero

        self._gpio_button = gpiozero.Button(self._config.button_pin, pull_up=True)
        self._gpio_button.when_pressed = on_press
        self._gpio_button.when_released = on_release
        logger.info("GPIO button configured on pin %s", self._config.button_pin)

    def _cleanup_gpio(self) -> None:
        if self._gpio_button is not None:
            try:
                self._gpio_button.close()
            except Exception:
                logger.debug("Error closing GPIO button", exc_info=True)
            self._gpio_button = None

    # ------------------------------------------------------------------
    # Keyboard helpers
    # ------------------------------------------------------------------

    def _setup_keyboard(self, on_press: Callable, on_release: Callable) -> None:
        import keyboard

        keyboard.on_press_key("space", lambda e: on_press())
        keyboard.on_release_key("space", lambda e: on_release())
        logger.info("Keyboard fallback active -- press SPACE to talk")

    def _cleanup_keyboard(self) -> None:
        try:
            import keyboard

            keyboard.unhook_all()
        except Exception:
            logger.debug("Error unhooking keyboard listeners", exc_info=True)
