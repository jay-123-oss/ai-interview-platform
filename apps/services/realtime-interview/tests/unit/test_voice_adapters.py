"""Unit tests for VAD, ASRAdapter, and TTSAdapter."""

from __future__ import annotations

import struct
import pytest

from src.voice_adapters import (
    ASRAdapter,
    TTSAdapter,
    VadDetector,
    VoiceProviderBlockedError,
    compute_pcm16_rms,
)


def test_vad_speech_and_end_of_speech() -> None:
    vad = VadDetector(energy_threshold=300.0, silence_frames_end=2)
    loud = struct.pack("<10h", *([2000] * 10))
    quiet = struct.pack("<10h", *([10] * 10))

    assert compute_pcm16_rms(loud) == 2000.0
    assert vad.process_frame(loud) == "speech"
    assert vad.process_frame(quiet) == "silence"
    assert vad.process_frame(quiet) == "end_of_speech"


@pytest.mark.asyncio
async def test_asr_and_tts_blocked_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ASR_API_KEY", raising=False)
    monkeypatch.delenv("TTS_API_KEY", raising=False)

    with pytest.raises(VoiceProviderBlockedError):
        await ASRAdapter().transcribe(b"RIFF....")

    with pytest.raises(VoiceProviderBlockedError):
        async for _ in TTSAdapter().synthesize_stream("Hello"):
            pass
