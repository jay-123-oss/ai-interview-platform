"""Voice Activity Detection, ASR, and TTS provider adapters for realtime-interview."""

from __future__ import annotations

import math
import os
import struct
import time
from dataclasses import dataclass
from typing import AsyncIterator

import httpx


class VoiceProviderBlockedError(RuntimeError):
    """Raised when ASR/TTS credentials are missing or rejected."""


def compute_pcm16_rms(pcm_bytes: bytes) -> float:
    """Compute RMS energy of 16-bit signed little-endian PCM audio for VAD."""
    if len(pcm_bytes) < 2:
        return 0.0
    count = len(pcm_bytes) // 2
    samples = struct.unpack(f"<{count}h", pcm_bytes[: count * 2])
    mean_sq = sum(s * s for s in samples) / count
    return round(math.sqrt(mean_sq), 2)


class VadDetector:
    """Simple energy-threshold Voice Activity Detection with end-of-speech hangover."""

    def __init__(self, energy_threshold: float = 400.0, silence_frames_end: int = 3) -> None:
        self.energy_threshold = energy_threshold
        self.silence_frames_end = silence_frames_end
        self._silent_count = 0
        self.in_speech = False

    def process_frame(self, pcm_bytes: bytes) -> str:
        rms = compute_pcm16_rms(pcm_bytes)
        if rms >= self.energy_threshold:
            self.in_speech = True
            self._silent_count = 0
            return "speech"
        if self.in_speech:
            self._silent_count += 1
            if self._silent_count >= self.silence_frames_end:
                self.in_speech = False
                self._silent_count = 0
                return "end_of_speech"
        return "silence"


@dataclass
class ASRResult:
    text: str
    latency_ms: float
    provider: str


class ASRAdapter:
    """Speech-to-text adapter (OpenAI Whisper / Deepgram compatible)."""

    async def transcribe(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> ASRResult:
        api_key = os.getenv("ASR_API_KEY", "")
        if not api_key:
            raise VoiceProviderBlockedError("BLOCKED_EXTERNAL_CREDENTIAL: ASR_API_KEY not set")
        base_url = os.getenv("ASR_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        t0 = time.monotonic()
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{base_url}/audio/transcriptions",
                headers={"Authorization": f"Bearer {api_key}"},
                data={"model": os.getenv("ASR_MODEL", "whisper-1")},
                files={"file": ("audio.wav", audio_bytes, mime_type)},
            )
            resp.raise_for_status()
            text = resp.json().get("text", "")
        return ASRResult(
            text=text,
            latency_ms=round((time.monotonic() - t0) * 1000, 2),
            provider="openai_whisper_compatible",
        )


class TTSAdapter:
    """Streaming Text-to-Speech adapter (OpenAI / ElevenLabs compatible)."""

    async def synthesize_stream(self, text: str) -> AsyncIterator[bytes]:
        api_key = os.getenv("TTS_API_KEY", "")
        if not api_key:
            raise VoiceProviderBlockedError("BLOCKED_EXTERNAL_CREDENTIAL: TTS_API_KEY not set")
        base_url = os.getenv("TTS_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        async with httpx.AsyncClient(timeout=20.0) as client:
            async with client.stream(
                "POST",
                f"{base_url}/audio/speech",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": os.getenv("TTS_MODEL", "tts-1"),
                    "voice": os.getenv("TTS_VOICE", "alloy"),
                    "input": text,
                },
            ) as resp:
                resp.raise_for_status()
                async for chunk in resp.aiter_bytes(chunk_size=4096):
                    yield chunk
