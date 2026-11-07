"""Makes the voice of the communicator: one WAV per phrase in the contract, with a robot effect.

    backend/.venv/bin/python tools/make_phrases.py                  # all phrases, engine "say" (macOS)
    backend/.venv/bin/python tools/make_phrases.py --only connected_low_energy
    backend/.venv/bin/python tools/make_phrases.py --check          # are all WAVs there? (exit code 1 if not)

Reads `phrases` (key -> text) from contract/messages.json, lets an engine speak each text, adds the robot
effect (ring modulation plus a short metallic echo, in pure Python) and writes mono 16 kHz 16 bit to
firmware/data/phrases/<key>.wav. Upload them with `cd firmware && pio run -e ota -t uploadfs` (or `-e dev`
over USB). The WAVs are in git, so only run this after a text changes.

A new engine (e.g. a better TTS service for production) is a class with `synthesize(text) -> bytes` (a WAV,
mono 16 kHz 16 bit) in ENGINES; firmware and backend do not change.
"""

import argparse
import io
import json
import math
import subprocess
import sys
import tempfile
import wave
from array import array
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contract" / "messages.json"
OUT_DIR = ROOT / "firmware" / "data" / "phrases"

SAMPLE_RATE = 16000  # what the firmware plays (firmware/lib/wav/src/wav.h)

# Robot effect: ring modulation (the voice times a low sine) mixed with the dry voice, then a short comb echo
RING_HZ = 70.0
DRY = 0.6
RING = 0.6
ECHO_MS = 6.0
ECHO_FEEDBACK = 0.45
PEAK = 0.9  # normalise to about -1 dBFS; the firmware sets the volume
FADE_MS = 10.0


class Engine(Protocol):
    """Text to speech: returns a WAV file (mono, 16 kHz, 16 bit) as bytes."""

    def synthesize(self, text: str) -> bytes: ...


class SayEngine:
    """macOS `say` (offline). Xander is the Dutch voice (nl_NL)."""

    def __init__(self, voice: str = "Xander") -> None:
        self.voice = voice

    def synthesize(self, text: str) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "phrase.wav"
            fmt = f"--data-format=LEI16@{SAMPLE_RATE}"
            subprocess.run(["say", "-v", self.voice, "-o", str(path), fmt, text], check=True)
            return path.read_bytes()


ENGINES: dict[str, Callable[[argparse.Namespace], Engine]] = {
    "say": lambda args: SayEngine(args.voice),
}


def load_phrases(contract: Path = CONTRACT) -> dict[str, str]:
    return dict(json.loads(contract.read_text(encoding="utf-8"))["phrases"])


def read_samples(data: bytes) -> array:
    """The samples of a WAV from an engine; refuses anything but mono 16 kHz 16 bit."""
    with wave.open(io.BytesIO(data), "rb") as wav:
        shape = (wav.getnchannels(), wav.getframerate(), wav.getsampwidth())
        if shape != (1, SAMPLE_RATE, 2):
            raise ValueError(
                f"engine gaf {shape[0]} kanaal/kanalen, {shape[1]} Hz, {shape[2] * 8} bit; "
                f"nodig is mono {SAMPLE_RATE} Hz 16 bit"
            )
        samples = array("h")
        samples.frombytes(wav.readframes(wav.getnframes()))
    if sys.byteorder == "big":
        samples.byteswap()
    return samples


def robot(samples: array) -> array:
    """Ring modulation plus a metallic comb echo, normalised to PEAK with short fades. Same length."""
    step = 2 * math.pi * RING_HZ / SAMPLE_RATE
    delay = int(SAMPLE_RATE * ECHO_MS / 1000)
    mixed: list[float] = []
    for n, x in enumerate(samples):
        y = x * (DRY + RING * math.sin(step * n))
        if n >= delay:
            y += ECHO_FEEDBACK * mixed[n - delay]
        mixed.append(y)
    peak = max((abs(v) for v in mixed), default=0.0)
    gain = PEAK * 32767 / peak if peak else 0.0
    fade = max(1, int(SAMPLE_RATE * FADE_MS / 1000))
    out = array("h", bytes(2 * len(mixed)))
    for n, v in enumerate(mixed):
        ramp = min(1.0, n / fade, (len(mixed) - 1 - n) / fade)
        out[n] = max(-32768, min(32767, round(v * gain * ramp)))
    return out


def to_wav(samples: array) -> bytes:
    data = array("h", samples)
    if sys.byteorder == "big":
        data.byteswap()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(data.tobytes())
    return buffer.getvalue()


def make_phrase(engine: Engine, text: str, effect: bool = True) -> bytes:
    samples = read_samples(engine.synthesize(text))
    return to_wav(robot(samples) if effect else samples)


def missing(phrases: dict[str, str], out_dir: Path) -> list[str]:
    return [key for key in phrases if not (out_dir / f"{key}.wav").is_file()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--engine", choices=sorted(ENGINES), default="say", help="tekst-naar-spraak (standaard: say)"
    )
    parser.add_argument("--voice", default="Xander", help="stem van de engine (say: Xander, nl_NL)")
    parser.add_argument("--only", action="append", metavar="SLEUTEL", help="alleen deze zin (mag vaker)")
    parser.add_argument("--no-effect", action="store_true", help="zonder robot-effect")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="map voor de WAV's")
    parser.add_argument("--contract", type=Path, default=CONTRACT, help=argparse.SUPPRESS)
    parser.add_argument("--check", action="store_true", help="controleer alleen of elke zin een WAV heeft")
    args = parser.parse_args(argv)

    phrases = load_phrases(args.contract)
    if args.check:
        absent = missing(phrases, args.out_dir)
        for key in absent:
            print(f"✗ {key}.wav ontbreekt in {args.out_dir}", file=sys.stderr)
        if not absent:
            print(f"✓ {len(phrases)} zinnen, alle WAV's aanwezig")
        return 1 if absent else 0

    unknown = sorted(set(args.only or []) - set(phrases))
    if unknown:
        print(f"✗ Onbekende zin(nen): {', '.join(unknown)} (zie phrases in het contract)", file=sys.stderr)
        return 1
    engine = ENGINES[args.engine](args)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for key, text in phrases.items():
        if args.only and key not in args.only:
            continue
        data = make_phrase(engine, text, effect=not args.no_effect)
        path = args.out_dir / f"{key}.wav"
        path.write_bytes(data)
        seconds = (len(data) - 44) / (2 * SAMPLE_RATE)
        print(
            f'✓ {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: "{text}" ({seconds:.1f} s)'
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
