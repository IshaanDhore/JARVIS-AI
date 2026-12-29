"""Wake word detection using openWakeWord (hey jarvis, laptop only).
Requires onnxruntime which is not available on Python 3.15.
Install Python 3.11/3.12 for full wake word support.
"""
import logging
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class WakeWordDetector:
    def __init__(
        self,
        wake_word: str = "hey jarvis",
        model_path: Optional[str] = None,
        threshold: float = 0.5,
        callback: Optional[Callable[[], None]] = None,
    ) -> None:
        self.wake_word = wake_word.lower()
        self.model_path = model_path
        self.threshold = threshold
        self.callback = callback
        self._model = None
        self._error: Optional[str] = None
        self._init_error()

    def _init_error(self) -> None:
        try:
            from openwakeword import Model  # noqa: F401
        except ImportError as exc:
            self._error = (
                f"openWakeWord dependencies not available (onnxruntime/scipy missing for Python 3.15). "
                f"Install Python 3.11 or 3.12 for wake word support. Error: {exc}"
            )
            logger.warning(self._error)

    def _load(self):
        if self._error:
            raise RuntimeError(self._error)
        if self._model is None:
            from openwakeword import Model
            self._model = Model(wakeword_models=[self.model_path] if self.model_path else None,
                                inference_framework="onnx")
            logger.info("openWakeWord model loaded")
        return self._model

    def is_available(self) -> bool:
        return self._error is None

    def error(self) -> Optional[str]:
        return self._error

    def detect(self, audio_samples) -> bool:
        """Run wake word detection on audio samples. Returns True if detected."""
        if self._error:
            return False
        model = self._load()
        if model is None:
            return False
        try:
            prediction = model.predict(audio_samples)
            for label, score in prediction.items():
                if score >= self.threshold:
                    logger.info(f"Wake word detected: {label} (score: {score:.3f})")
                    if self.callback:
                        self.callback()
                    return True
            return False
        except Exception as exc:
            logger.error(f"Wake word detection error: {exc}")
            return False

    def set_callback(self, callback: Callable[[], None]) -> None:
        self.callback = callback
