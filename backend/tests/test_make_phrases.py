"""tools/make_phrases.py: phrases from the contract, robot effect and WAV format, with a fake engine."""

import io
import json
import math
import sys
import wave
from array import array
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import make_phrases  # noqa: E402 - lives in tools/, found through the path above

from app.iot import contract  # noqa: E402


def sine_wav(seconds: float = 0.5, rate: int = 16000, channels: int = 1) -> bytes:
    frames = array(
        "h", (int(8000 * math.sin(2 * math.pi * 440 * n / rate)) for n in range(int(rate * seconds)))
    )
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(frames.tobytes() * channels)
    return buffer.getvalue()


class FakeEngine:
    """Speaks every text as a short tone and remembers what it was asked."""

    def __init__(self, data: bytes | None = None) -> None:
        self.texts: list[str] = []
        self.data = data or sine_wav()

    def synthesize(self, text: str) -> bytes:
        self.texts.append(text)
        return self.data


def read_wav(path_or_bytes: Path | bytes) -> tuple[tuple[int, int, int], array]:
    source = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else str(path_or_bytes)
    with wave.open(source, "rb") as wav:
        shape = (wav.getnchannels(), wav.getframerate(), wav.getsampwidth())
        samples = array("h", wav.readframes(wav.getnframes()))
    return shape, samples


def test_phrases_come_from_the_contract():
    assert make_phrases.load_phrases() == contract.PHRASES


def test_robot_effect_keeps_length_and_format_and_stays_in_range():
    data = make_phrases.make_phrase(FakeEngine(), "Hallo")
    shape, samples = read_wav(data)
    assert shape == (1, 16000, 2)  # what the firmware plays (lib/wav)
    assert len(samples) == 8000
    assert data[:4] == b"RIFF" and data[36:40] == b"data"  # plain 44-byte header
    peak = max(abs(s) for s in samples)
    assert 0.85 * 32767 <= peak <= 32767
    assert samples[0] == 0 and samples[-1] == 0  # faded in and out: no click
    _, dry = read_wav(make_phrases.make_phrase(FakeEngine(), "Hallo", effect=False))
    assert list(dry) != list(samples)


def test_silence_stays_silence():
    silent = FakeEngine(sine_wav(0.0))
    _, samples = read_wav(make_phrases.make_phrase(silent, "stil"))
    assert len(samples) == 0


def test_wrong_engine_output_is_refused():
    with pytest.raises(ValueError, match="mono 16000 Hz"):
        make_phrases.make_phrase(FakeEngine(sine_wav(rate=22050)), "Hallo")
    with pytest.raises(ValueError, match="mono"):
        make_phrases.make_phrase(FakeEngine(sine_wav(channels=2)), "Hallo")


def test_main_writes_one_wav_per_phrase_with_the_chosen_engine(tmp_path, monkeypatch):
    engine = FakeEngine()
    monkeypatch.setitem(make_phrases.ENGINES, "fake", lambda args: engine)
    contract_file = tmp_path / "messages.json"
    contract_file.write_text(json.dumps({"phrases": {"a_b": "Een.", "c_d": "Twee."}}), encoding="utf-8")
    out = tmp_path / "phrases"
    base = ["--engine", "fake", "--contract", str(contract_file), "--out-dir", str(out)]

    assert make_phrases.main([*base, "--check"]) == 1
    assert make_phrases.main([*base, "--only", "c_d"]) == 0
    assert engine.texts == ["Twee."]
    assert sorted(p.name for p in out.iterdir()) == ["c_d.wav"]

    assert make_phrases.main(base) == 0
    assert engine.texts == ["Twee.", "Een.", "Twee."]
    for name in ("a_b.wav", "c_d.wav"):
        assert read_wav(out / name)[0] == (1, 16000, 2)
    assert make_phrases.main([*base, "--check"]) == 0
    assert make_phrases.main([*base, "--only", "nope"]) == 1


def test_committed_wavs_match_the_contract():
    """Every phrase in the contract has a WAV in firmware/data/phrases (run tools/make_phrases.py)."""
    assert make_phrases.missing(contract.PHRASES, make_phrases.OUT_DIR) == []
    for key in contract.PHRASES:
        assert read_wav(make_phrases.OUT_DIR / f"{key}.wav")[0] == (1, 16000, 2)
