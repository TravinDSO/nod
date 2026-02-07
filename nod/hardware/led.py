"""Status LED with GPIO and no-op fallback."""

import logging

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class StatusLED:
    """Controls a status LED via gpiozero, with a no-op fallback."""

    def __init__(self, config: NodConfig) -> None:
        self._led = None
        if not config.dev_mode:
            try:
                from gpiozero import LED
                self._led = LED(config.led_pin)
                logger.info("StatusLED on GPIO pin %d", config.led_pin)
            except (ImportError, Exception):
                logger.info("GPIO LED unavailable -- using no-op fallback")
        else:
            logger.info("Dev mode -- LED is no-op")

    def on(self) -> None:
        """Turn the LED on (solid)."""
        if self._led:
            self._led.on()
        logger.debug("LED on")

    def off(self) -> None:
        """Turn the LED off."""
        if self._led:
            self._led.off()
        logger.debug("LED off")

    def blink(self, on_time: float = 0.5, off_time: float = 0.5) -> None:
        """Blink the LED."""
        if self._led:
            self._led.blink(on_time=on_time, off_time=off_time)
        logger.debug("LED blink (on=%.1f, off=%.1f)", on_time, off_time)

    def cleanup(self) -> None:
        """Release the LED resource."""
        if self._led:
            try:
                self._led.off()
                self._led.close()
            except Exception:
                logger.debug("Error cleaning up LED", exc_info=True)
            self._led = None
