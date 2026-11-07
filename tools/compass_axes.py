"""Find how the compass (LIS3MDL) sits against the accelerometer (LSM6DS3TR-C): the axis map MAG_AXES in
firmware/src/pins.h.

    backend/.venv/bin/python tools/compass_axes.py firebeetle                 # 60 s, turn and tilt meanwhile
    backend/.venv/bin/python tools/compass_axes.py firebeetle --seconds 90 --save /tmp/assen.csv
    backend/.venv/bin/python tools/compass_axes.py --input /tmp/assen.csv     # analyse a recording again

Records the live stream of the device (command `live` at 10 Hz, straight on the broker with the admin
account from .env, like watch_device.py) with the diagnosis of the compass: the calibrated field in the own
axes of the LIS3MDL (mag_x/y/z_ut, firmware 0.6.2 or newer) and the acceleration (acc_x/y/z). Meanwhile, turn
the communicator slowly round and tilt it in all directions (up to ~45 degrees, also on its side).

The angle between the field of the earth and "up" stays the same however the device is held (in the
Netherlands ~157 degrees: inclination ~67 degrees), but only when the field is in the axes of the
accelerometer. The tool tries all 24 rotations of the axes (signed permutations with determinant +1) and ranks
them by the spread of that angle, using only readings with |a| between 0.9 and 1.1 g (no swinging). It prints
the ranking, the best mirror when that fits clearly better (a sign error that no rotation can fix), and the
line for pins.h.
Exit code 0 with a clear winner, 1 without (too few readings, too little movement, no clear gap).
"""

import argparse
import asyncio
import itertools
import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import aiomqtt

import watch_device
from devtools import contract, mqtt_admin

Vec = tuple[float, float, float]
Axes = tuple[int, int, int]

STANDARD_GRAVITY = 9.80665
MIN_G, MAX_G = 0.9, 1.1
EXPECTED_ANGLE_DEG = 157.0  # between the field and "up" in the Netherlands (90 + inclination ~67)
SAME_AXES: Axes = (1, 2, 3)
RATE_HZ = 10
MIN_SAMPLES = 50
MIN_TILT_DEG = 25.0  # the largest tilt from the mean "up" needed for a fit
MIN_SIDEWAYS = math.sin(math.radians(8))  # tilted in two directions: the smaller spread across "up"
MIN_TURN_DEG = 180.0  # turned round at least this far (in steps of 30 degrees)
MAX_FIELD_SPREAD = 0.06  # the strength of the field may vary this much (share) with a good calibration
MAX_BEST_SPREAD_DEG = 4.0  # the best map must keep the angle this constant, else the calibration is off
CLEAR_GAP = 1.5  # the second best must spread at least this many times more than the best
MIRROR_BETTER = 0.5  # a mirror is reported when it spreads less than this times the best rotation
SHOW = 5

MAG_KEYS = ("mag_x_ut", "mag_y_ut", "mag_z_ut")
ACC_KEYS = ("acc_x", "acc_y", "acc_z")
assert set(MAG_KEYS + ACC_KEYS) <= set(contract.MEASUREMENTS)


@dataclass(frozen=True)
class Sample:
    mag: Vec  # uT, own axes of the LIS3MDL (calibrated)
    acc: Vec  # m/s2, axes of the LSM6DS3TR-C, pointing up at rest


@dataclass(frozen=True)
class Fit:
    axes: Axes
    spread_deg: float  # standard deviation of the angle between the mapped field and "up"
    mean_deg: float
    rotation: bool  # determinant +1 (a mirror otherwise)


@dataclass(frozen=True)
class Motion:
    tilt_deg: float  # the largest angle between "up" and its mean
    sideways: float  # the smaller spread across the mean "up" (sine): tilted in two directions
    turn_deg: float  # how far round the device turned, in steps of 30 degrees


@dataclass(frozen=True)
class Report:
    received: int
    usable: int
    ranking: list[Fit]  # the 24 rotations, best first
    best_mirror: Fit | None  # only when it fits clearly better than the best rotation
    motion: Motion | None
    field_ut: float  # mean strength of the field (the same in any axes)
    field_spread: float  # its standard deviation as a share of the mean: large = calibration off
    clear: bool
    problems: list[str]


# --- Maths --------------------------------------------------------------------------------------------


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a: Vec) -> float:
    return math.sqrt(_dot(a, a))


def _unit(a: Vec) -> Vec:
    n = _norm(a)
    return (a[0] / n, a[1] / n, a[2] / n)


def _angle_deg(a: Vec, b: Vec) -> float:
    c = _dot(a, b) / (_norm(a) * _norm(b))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def handedness(axes: Axes) -> int:
    """+1 for a rotation, -1 for a mirror, 0 when not a signed permutation of 1, 2, 3 (like the firmware)."""
    indices = [abs(a) - 1 for a in axes]
    if sorted(indices) != [0, 1, 2]:
        return 0
    even = (indices[1] - indices[0]) % 3 == 1
    signs = math.prod(1 if a > 0 else -1 for a in axes)
    return (1 if even else -1) * signs


SIGNED_PERMUTATIONS: list[Axes] = [
    (p[0] * s[0], p[1] * s[1], p[2] * s[2])
    for p in itertools.permutations((1, 2, 3))
    for s in itertools.product((1, -1), repeat=3)
]
ROTATIONS = [a for a in SIGNED_PERMUTATIONS if handedness(a) == 1]
MIRRORS = [a for a in SIGNED_PERMUTATIONS if handedness(a) == -1]


def remap(axes: Axes, v: Vec) -> Vec:
    """Output axis i = sign * source axis (1 = x, 2 = y, 3 = z), like compass_math::remap in the firmware."""
    out = [math.copysign(1, a) * v[abs(a) - 1] for a in axes]
    return (out[0], out[1], out[2])


def raw_of(axes: Axes, field: Vec) -> Vec:
    """What a LIS3MDL rotated by `axes` reads when the field is `field` in the axes of the accelerometer."""
    raw = [0.0, 0.0, 0.0]
    for i, a in enumerate(axes):
        raw[abs(a) - 1] = math.copysign(1, a) * field[i]
    return (raw[0], raw[1], raw[2])


def pins_line(axes: Axes) -> str:
    return f"constexpr int8_t MAG_AXES[3] = {{{axes[0]}, {axes[1]}, {axes[2]}}};"


def usable(samples: list[Sample]) -> list[Sample]:
    """Readings without swinging: |a| between 0.9 and 1.1 g, and a field."""
    return [s for s in samples if MIN_G <= _norm(s.acc) / STANDARD_GRAVITY <= MAX_G and _norm(s.mag) > 1.0]


def fit(axes: Axes, samples: list[Sample]) -> Fit:
    angles = [_angle_deg(remap(axes, s.mag), s.acc) for s in samples]
    mean = sum(angles) / len(angles)
    spread = math.sqrt(sum((a - mean) ** 2 for a in angles) / len(angles))
    return Fit(axes, spread, mean, handedness(axes) == 1)


def motion(samples: list[Sample], axes: Axes) -> Motion:
    """How much the device was tilted and turned (needs the field in the axes of the accelerometer)."""
    ups = [_unit(s.acc) for s in samples]
    mean_up = _unit((sum(u[0] for u in ups), sum(u[1] for u in ups), sum(u[2] for u in ups)))
    tilt = max(_angle_deg(u, mean_up) for u in ups)
    # Spread of "up" across the mean, in two directions (2x2 covariance, the smaller eigenvalue)
    helper: Vec = (1.0, 0.0, 0.0) if abs(mean_up[0]) < 0.9 else (0.0, 1.0, 0.0)
    e1 = _unit(_cross(mean_up, helper))
    e2 = _cross(mean_up, e1)
    p = [(_dot(u, e1), _dot(u, e2)) for u in ups]
    m1 = sum(a for a, _ in p) / len(p)
    m2 = sum(b for _, b in p) / len(p)
    c11 = sum((a - m1) ** 2 for a, _ in p) / len(p)
    c22 = sum((b - m2) ** 2 for _, b in p) / len(p)
    c12 = sum((a - m1) * (b - m2) for a, b in p) / len(p)
    smaller = (c11 + c22) / 2 - math.sqrt(((c11 - c22) / 2) ** 2 + c12**2)
    # Turning: the direction of the horizontal field around "up", in bins of 30 degrees
    bins = set()
    for s, u in zip(samples, ups, strict=True):
        m = remap(axes, s.mag)
        h = tuple(m[i] - _dot(m, u) * u[i] for i in range(3))
        bins.add(int(math.degrees(math.atan2(_dot(h, e2), _dot(h, e1))) % 360 // 30))
    return Motion(tilt, math.sqrt(max(0.0, smaller)), 30.0 * len(bins))


def analyse(samples: list[Sample]) -> Report:
    good = usable(samples)
    problems: list[str] = []
    if len(good) < MIN_SAMPLES:
        problems.append(
            f"te weinig bruikbare metingen ({len(good)} van {len(samples)}, minstens {MIN_SAMPLES}): "
            "beweeg rustiger, of zet firmware 0.6.2 of nieuwer op het apparaat"
        )
        return Report(len(samples), len(good), [], None, None, 0.0, 0.0, False, problems)
    # The mirror -P of every map P has the same spread (angle 180 - a): only a field below the horizon (mean
    # angle with "up" above 90 degrees) is real, so those come first
    ranking = sorted((fit(a, good) for a in ROTATIONS), key=lambda f: (f.mean_deg < 90, f.spread_deg))
    best = ranking[0]
    mirrors = sorted(
        (f for f in (fit(a, good) for a in MIRRORS) if f.mean_deg > 90), key=lambda f: f.spread_deg
    )
    best_mirror = mirrors[0] if mirrors and mirrors[0].spread_deg < MIRROR_BETTER * best.spread_deg else None
    moved = motion(good, best.axes)
    # The strength of the field does not depend on the axes: if it varies while turning, the calibration (hard
    # and soft iron) is off or there is metal nearby, and no axis map can help
    strengths = [_norm(s.mag) for s in good]
    field = sum(strengths) / len(strengths)
    field_spread = math.sqrt(sum((f - field) ** 2 for f in strengths) / len(strengths)) / field
    if field_spread > MAX_FIELD_SPREAD:
        problems.append(
            f"de sterkte van het veld wisselt {field_spread * 100:.0f}% (gemiddeld {field:.0f} µT): "
            "kalibreer het kompas opnieuw, verder van metaal"
        )
    elif best.spread_deg > MAX_BEST_SPREAD_DEG:
        problems.append(
            f"zelfs de beste omzetting spreidt {best.spread_deg:.1f}°: kalibreer opnieuw, verder van metaal"
        )
    if moved.tilt_deg < MIN_TILT_DEG or moved.sideways < MIN_SIDEWAYS:
        problems.append(
            f"te weinig gekanteld (hoogstens {moved.tilt_deg:.0f}°, "
            f"{'één richting' if moved.sideways < MIN_SIDEWAYS else 'twee richtingen'}): "
            "kantel verder, naar voren, achteren en opzij"
        )
    if moved.turn_deg < MIN_TURN_DEG:
        problems.append(f"te weinig rondgedraaid ({moved.turn_deg:.0f}°): draai ook een paar keer rond")
    if ranking[1].spread_deg < CLEAR_GAP * best.spread_deg:
        problems.append(
            f"geen duidelijke winnaar (nummer 2 spreidt {ranking[1].spread_deg:.1f}° tegen "
            f"{best.spread_deg:.1f}°)"
        )
    if best.mean_deg < 90:
        problems.append(
            f"het veld wijst omhoog (gemiddeld {best.mean_deg:.0f}° met omhoog, verwacht ~157°): "
            "klopt het teken van de versnelling?"
        )
    return Report(
        len(samples), len(good), ranking, best_mirror, moved, field, field_spread, not problems, problems
    )


def format_axes(axes: Axes) -> str:
    return "{" + ", ".join(f"{a:+d}" for a in axes) + "}"


def format_report(report: Report) -> list[str]:
    lines = [
        f"Metingen: {report.received} ontvangen, {report.usable} bruikbaar "
        f"(|a| tussen {MIN_G:g} en {MAX_G:g} g)".replace(".", ",")
    ]
    if report.motion is not None:
        m = report.motion
        lines.append(
            f"Beweging: gekanteld tot {m.tilt_deg:.0f}° "
            f"({'twee richtingen' if m.sideways >= MIN_SIDEWAYS else 'één richting'}), "
            f"rondgedraaid {m.turn_deg:.0f}°"
        )
    if report.ranking:
        lines.append(
            f"Veld: gemiddeld {report.field_ut:.1f} µT, wisselt {report.field_spread * 100:.1f}% "
            f"(verwacht ~49 µT, goed onder {MAX_FIELD_SPREAD * 100:.0f}%)"
        )
        lines.append(
            f"Rangorde van de 24 draaiingen (spreiding van de hoek tussen veld en omhoog; "
            f"verwacht gemiddeld ~{EXPECTED_ANGLE_DEG:.0f}°):"
        )
        for i, f in enumerate(report.ranking[:SHOW], start=1):
            now = "  (staat nu in pins.h)" if f.axes == SAME_AXES else ""
            lines.append(
                f"  {i:2d}. {format_axes(f.axes)}  spreiding {f.spread_deg:5.1f}°  "
                f"gemiddeld {f.mean_deg:5.1f}°{now}"
            )
        place = next(i for i, f in enumerate(report.ranking, start=1) if f.axes == SAME_AXES)
        if place > SHOW:
            same = report.ranking[place - 1]
            lines.append(
                f"  {place:2d}. {format_axes(SAME_AXES)}  spreiding {same.spread_deg:5.1f}°  "
                f"gemiddeld {same.mean_deg:5.1f}°  (staat nu in pins.h)"
            )
    if report.best_mirror is not None:
        f = report.best_mirror
        lines.append(
            f"Let op: de spiegeling {format_axes(f.axes)} past duidelijk beter "
            f"(spreiding {f.spread_deg:.1f}°, gemiddeld {f.mean_deg:.1f}°). Een spiegeling kan niet in "
            "MAG_AXES: één as van een sensor heeft een ander teken dan verwacht. Leg dit voor."
        )
    for problem in report.problems:
        lines.append(f"✗ {problem}")
    if report.ranking:
        best = report.ranking[0]
        if not report.clear:
            lines.append(
                f"Voorlopig beste: {pins_line(best.axes)}  (neem opnieuw op voor een zekere uitkomst)"
            )
        elif best.axes == SAME_AXES:
            lines.append(f"✓ De assen kloppen al: {pins_line(best.axes)} hoeft niet te veranderen.")
        else:
            lines.append("✓ Zet in firmware/src/pins.h (en lijn daarna de ring opnieuw uit):")
            lines.append(f"  {pins_line(best.axes)}")
    return lines


# --- Recording ----------------------------------------------------------------------------------------


def sample_of(data: dict[str, object]) -> Sample | None:
    """A sample from the data of a live message; None without the diagnosis (older firmware, no IMU)."""
    values = [data.get(k) for k in (*MAG_KEYS, *ACC_KEYS)]
    if not all(isinstance(v, int | float) and not isinstance(v, bool) for v in values):
        return None
    f = [float(v) for v in values if isinstance(v, int | float)]
    return Sample((f[0], f[1], f[2]), (f[3], f[4], f[5]))


def read_recording(path: Path) -> list[dict[str, object]]:
    """A recording: one line per live message, `<seconds>;<json of data>` (also the format of --save)."""
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        _, sep, raw = line.partition(";")
        if sep and raw.strip():
            data = json.loads(raw)
            if isinstance(data, dict):
                rows.append(data)
    return rows


def write_recording(path: Path, rows: list[tuple[float, dict[str, object]]]) -> None:
    path.write_text("".join(f"{t:.2f};{json.dumps(d)}\n" for t, d in rows), encoding="utf-8")


async def record(
    client: aiomqtt.Client, device_id: str, seconds: int
) -> list[tuple[float, dict[str, object]]]:
    """Starts `live` at 10 Hz for `seconds` and collects the data of every live message."""
    live_topic = contract.topic(device_id, contract.KIND_LIVE)
    await client.subscribe(live_topic, qos=0)
    command = watch_device.command_message(contract.CMD_LIVE, {"seconds": seconds, "rate_hz": RATE_HZ})
    await client.publish(
        contract.topic(device_id, contract.KIND_CMD), command.model_dump_json(), qos=contract.CMD_QOS
    )
    rows: list[tuple[float, dict[str, object]]] = []
    start = time.monotonic()
    next_note = 10.0
    try:
        async with asyncio.timeout(seconds + 3):
            async for message in client.messages:
                if message.topic.value != live_topic or not isinstance(message.payload, bytes):
                    continue
                try:
                    live = contract.Live.model_validate_json(message.payload)
                except ValueError:
                    continue
                t = time.monotonic() - start
                rows.append((t, dict(live.data)))
                if t >= next_note:
                    print(f"  {t:.0f} s: {len(rows)} berichten", flush=True)
                    next_note += 10
    except TimeoutError:
        pass
    return rows


def parse_args(argv: list[str]) -> argparse.Namespace:
    broker = mqtt_admin()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("device_id", nargs="?", help="het apparaat (niet nodig met --input)")
    parser.add_argument("--seconds", type=int, default=60, help="duur van de opname (10-300, standaard 60)")
    parser.add_argument("--save", type=Path, help="bewaar de opname in dit bestand")
    parser.add_argument("--input", type=Path, help="analyseer een bewaarde opname in plaats van op te nemen")
    parser.add_argument("--host", default=broker["host"], help="adres van de broker (MQTT_HOST)")
    parser.add_argument("--port", type=int, default=int(broker["port"]), help="poort (MQTT_PORT in .env)")
    args = parser.parse_args(argv)
    if args.input is None and not args.device_id:
        parser.error("geef een apparaat of --input")
    if not 10 <= args.seconds <= contract.LIVE_SECONDS_MAX:
        parser.error(f"--seconds moet tussen 10 en {contract.LIVE_SECONDS_MAX} liggen")
    return args


async def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.input is not None:
        rows = read_recording(args.input)
    else:
        print(
            f"Opname van '{args.device_id}': {args.seconds} s live op {RATE_HZ} Hz. Draai de communicator "
            "langzaam rond en kantel hem in alle richtingen (tot ~45°, ook op zijn zij).",
            flush=True,
        )
        try:
            async with watch_device.connect(args.host, args.port) as client:
                recorded = await record(client, args.device_id, args.seconds)
        except aiomqtt.MqttError as error:
            print(f"✗ Broker niet bereikbaar op {args.host}:{args.port} ({error})", file=sys.stderr)
            return 1
        if args.save is not None:
            write_recording(args.save, recorded)
            print(f"Opname bewaard in {args.save}")
        rows = [d for _, d in recorded]
    samples = [s for s in (sample_of(d) for d in rows) if s is not None]
    if rows and not samples:
        print("✗ Geen diagnose in de live-stream (mag_x_ut, acc_x, …): firmware 0.6.2 of nieuwer nodig")
        return 1
    report = analyse(samples)
    for line in format_report(report):
        print(line)
    return 0 if report.clear else 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main(sys.argv[1:])))
    except KeyboardInterrupt:
        print("\nGestopt.")
