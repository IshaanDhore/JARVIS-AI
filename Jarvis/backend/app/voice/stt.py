"""Speech-to-text using faster-whisper (base.en, int8, CPU).
Requires onnxruntime which is not available on Python 3.15.
Install Python 3.11/3.12 for full STT support.
"""
import logging
import tempfile
import os
from typing import Optional

logger = logging.getLogger(__name__)


class STT:
    def __init__(self, model_size: str = "base.en", device: str = "cpu", compute_type: str = "int8") -> None:
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self._model: Optional[object] = None
        self._error: Optional[str] = None
        self._init_error()

    def _init_error(self) -> None:
        try:
            from faster_whisper import WhisperModel  # noqa: F401
        except ImportError as exc:
            self._error = (
                f"faster-whisper dependencies not available (onnxruntime missing for Python 3.15). "
                f"Install Python 3.11 or 3.12 for STT support. Error: {exc}"
            )
            logger.warning(self._error)

    def _load(self):
        if self._error:
            raise RuntimeError(self._error)
        if self._model is None:
            from faster_whisper import WhisperModel
            logger.info(f"Loading faster-whisper model: {self.model_size} ({self.device}, {self.compute_type})")
            self._model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
        return self._model

    def transcribe_file(self, file_path: str) -> str:
        """Transcribe an audio file to text."""
        model = self._load()
        segments, info = model.transcribe(file_path, beam_size=5, vad_filter=True)
        text = " ".join(segment.text for segment in segments)
        logger.info(f"STT result: {text[:100]}...")
        return text.strip()

    def transcribe_bytes(self, audio_bytes: bytes, sample_rate: int = 16000) -> str:
        """Transcribe raw audio bytes (WAV format expected)."""
        model = self._load()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name
        try:
            segments, info = model.transcribe(tmp_path, beam_size=5, vad_filter=True)
            text = " ".join(segment.text for segment in segments)
            return text.strip()
        finally:
            os.unlink(tmp_path)

    def is_available(self) -> bool:
        return self._error is None

    def error(self) -> Optional[str]:
        return self._error
