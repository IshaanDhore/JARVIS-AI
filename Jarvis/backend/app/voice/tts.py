"""Text-to-speech: Edge TTS (online) and SAPI (offline, Windows)."""
import logging
import asyncio
import tempfile
import os
from typing import Optional, List

logger = logging.getLogger(__name__)


class TTS:
    def __init__(self, voice: str = "en-US-AriaNeural", rate: str = "+0%", volume: str = "+0%") -> None:
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self._sapi_available = None

    def _sapi(self):
        """Lazy-load Windows SAPI for offline TTS."""
        if self._sapi_available is None:
            try:
                import win32com.client
                self._sapi = win32com.client.Dispatch("SAPI.SpVoice")
                self._sapi_available = True
            except Exception as exc:
                logger.warning(f"SAPI TTS not available: {exc}")
                self._sapi = None
                self._sapi_available = False
        return self._sapi if self._sapi_available else None

    async def speak_edge(self, text: str, output_path: Optional[str] = None) -> str:
        """Synthesize speech using Edge TTS (online). Returns path to audio file."""
        try:
            import edge_tts
        except ImportError:
            logger.error("edge-tts not installed. Run: pip install edge-tts")
            raise

        communicate = edge_tts.Communicate(text, voice=self.voice, rate=self.rate, volume=self.volume)
        if output_path is None:
            fd, output_path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
        await communicate.save(output_path)
        logger.info(f"Edge TTS saved to {output_path}")
        return output_path

    def speak_sapi(self, text: str) -> None:
        """Speak text using Windows SAPI (offline)."""
        sapi = self._sapi()
        if sapi is None:
            raise RuntimeError("SAPI TTS not available on this system")
        sapi.Speak(text)
        logger.info(f"SAPI TTS spoke: {text[:100]}...")

    async def speak_streaming(self, sentences: List[str], output_dir: Optional[str] = None) -> List[str]:
        """Stream TTS sentence by sentence. Returns list of audio file paths."""
        paths = []
        for sentence in sentences:
            if not sentence.strip():
                continue
            path = await self.speak_edge(sentence, output_path=None)
            paths.append(path)
        return paths

    def is_edge_available(self) -> bool:
        try:
            import edge_tts
            return True
        except ImportError:
            return False

    def is_sapi_available(self) -> bool:
        return self._sapi() is not None
