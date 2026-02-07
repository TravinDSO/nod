"""Entry point for the nod voice assistant."""

import logging
import signal
import sys
import threading

from nod.config import get_config
from nod.hardware.button import ButtonHandler
from nod.hardware.usb_monitor import USBMonitor
from nod.pipeline import NodPipeline

logger = logging.getLogger(__name__)


def _sounddevice_available() -> bool:
    """Check if sounddevice can load (requires PortAudio)."""
    try:
        import sounddevice  # noqa: F401
        return True
    except OSError:
        return False


def main() -> None:
    config = get_config()
    config.ensure_directories()

    logging.basicConfig(
        level=getattr(logging, config.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger.info("Starting nod (dev_mode=%s)", config.dev_mode)

    pipeline = NodPipeline(config)
    audio_input_ok = _sounddevice_available()

    # ---- USB monitor ----
    usb_monitor = USBMonitor(config)
    usb_monitor.start(
        lambda path: threading.Thread(
            target=pipeline.handle_usb_insertion,
            args=(path,),
            daemon=True,
        ).start()
    )

    # ---- Startup announcement ----
    try:
        audio = pipeline.tts.synthesize("Nod is ready.")
        pipeline.player.play(audio)
    except Exception:
        logger.warning("Could not play startup announcement", exc_info=True)
        try:
            pipeline.player.play_tone(frequency=880, duration=0.3)
        except Exception:
            logger.warning("Could not play startup tone either", exc_info=True)

    # ---- Choose input mode ----
    if audio_input_ok:
        _run_push_to_talk(config, pipeline)
    elif config.dev_mode:
        _run_text_input(pipeline)
    else:
        logger.error("sounddevice is required for push-to-talk on the Pi")
        sys.exit(1)

    # ---- Cleanup ----
    logger.info("Cleaning up...")
    usb_monitor.stop()
    pipeline.shutdown()
    logger.info("Goodbye!")


def _run_push_to_talk(config, pipeline: NodPipeline) -> None:
    """Push-to-talk mode using spacebar or GPIO button."""
    recording = threading.Event()

    def on_press():
        logger.info("Button pressed -- recording")
        pipeline.player.play_tone(frequency=600, duration=0.15)
        pipeline.recorder.start_recording()
        recording.set()

    def on_release():
        if not recording.is_set():
            return
        recording.clear()
        logger.info("Button released -- processing")
        wav_bytes = pipeline.recorder.stop_recording()
        threading.Thread(
            target=pipeline.handle_question,
            args=(wav_bytes,),
            daemon=True,
        ).start()

    button = ButtonHandler(config)
    button.setup(on_press, on_release)

    mode = "SPACE bar" if button.is_dev_mode else "GPIO button"
    logger.info("Ready! Press %s to talk. Ctrl+C to quit.", mode)

    shutdown_event = threading.Event()

    def _signal_handler(signum, frame):  # noqa: ARG001
        logger.info("Received signal %d -- shutting down", signum)
        shutdown_event.set()

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    try:
        shutdown_event.wait()
    except KeyboardInterrupt:
        pass

    button.cleanup()


def _run_text_input(pipeline: NodPipeline) -> None:
    """Text input mode when sounddevice/PortAudio is unavailable."""
    logger.info("sounddevice unavailable -- using text input mode")
    print("\nType your questions below. Enter 'quit' to exit.\n")

    while True:
        try:
            question = input("> ")
            if question.strip().lower() in ("quit", "exit", "q"):
                break
            if question.strip():
                threading.Thread(
                    target=pipeline.handle_question_text,
                    args=(question.strip(),),
                    daemon=True,
                ).start()
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == "__main__":
    main()
