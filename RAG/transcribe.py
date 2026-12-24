"""Speech to text with Whisper, in Hindi and English."""

import io
import os
from functools import lru_cache

from faster_whisper import WhisperModel


@lru_cache(maxsize=1)
def whisper_model():
    # The multilingual model, not "small.en". Downloaded on first use (about 0.5 GB).
    return WhisperModel(os.getenv("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")


def transcribe(audio_bytes):
    """Transcribe a recording in any common format. Returns "" if there is no speech."""
    segments, _ = whisper_model().transcribe(io.BytesIO(audio_bytes), vad_filter=True)
    return " ".join(segment.text.strip() for segment in segments).strip()
