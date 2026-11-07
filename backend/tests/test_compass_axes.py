"""tools/compass_axes.py: finds the axis map of the compass from synthetic readings (no broker, no device)."""

import asyncio
import math
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import compass_axes  # noqa: E402 - lives in tools/, found through the path above
from compass_axes import Axes, Sample, Vec  # noqa: E402

# The field of the earth in the Netherlands (east, north, up): 49 uT, inclination 67 degrees, pointing down
FIELD: Vec = (0.0, 49 * math.cos(math.radians(67)), -49 * math.sin(math.radians(67)))
GRAVITY_UP: Vec = (0.0, 0.0, 9.81)


def rotation(heading_deg: float, tilt_deg: float, tilt_azimuth_deg: float) -> list[Vec]:
    """The board axes x, y, z in the world: turned to `heading_deg`, then tilted around a horizontal axis."""
    h = math.radians(heading_deg)
    axes: list[Vec] = [(math.cos(h), -math.sin(h), 0.0), (math.sin(h), math.cos(h), 0.0), (0.0, 0.0, 1.0)]
    k = (math.cos(math.radians(tilt_azimuth_deg)), math.sin(math.radians(tilt_azimuth_deg)), 0.0)
    t = math.radians(tilt_deg)

    def rotate(v: Vec) -> Vec:
        c, s = math.cos(t), math.sin(t)
        kxv = (k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0])
        kv = k[0] * v[0] + k[1] * v[1] + k[2] * v[2]
        out = [v[i] * c + kxv[i] * s + k[i] * kv * (1 - c) for i in range(3)]
        return (out[0], out[1], out[2])

    return [rotate(a) for a in axes]


def body(axes: list[Vec], v: Vec) -> Vec:
    return (
        sum(a * b for a, b in zip(axes[0], v, strict=True)),
        sum(a * b for a, b in zip(axes[1], v, strict=True)),
        sum(a * b for a, b in zip(axes[2], v, strict=True)),
    )


def recording(
    true_axes: Axes, count: int = 400, max_tilt: float = 45, noise_ut: float = 0.4, seed: int = 1
) -> list[Sample]:
    """The user turns and tilts the communicator; the LIS3MDL sits rotated by `true_axes`."""
    rng = random.Random(seed)
    samples = []
    for _ in range(count):
        axes = rotation(rng.uniform(0, 360), rng.uniform(0, max_tilt), rng.uniform(0, 360))
        field = body(axes, FIELD)
        raw = compass_axes.raw_of(true_axes, field)
        raw = (
            raw[0] + rng.gauss(0, noise_ut),
            raw[1] + rng.gauss(0, noise_ut),
            raw[2] + rng.gauss(0, noise_ut),
        )
        acc = body(axes, GRAVITY_UP)
        acc = (acc[0] + rng.gauss(0, 0.05), acc[1] + rng.gauss(0, 0.05), acc[2] + rng.gauss(0, 0.05))
        samples.append(Sample(raw, acc))
    return samples


def test_there_are_24_rotations_and_24_mirrors():
    assert len(compass_axes.SIGNED_PERMUTATIONS) == 48
    assert len(compass_axes.ROTATIONS) == 24
    assert len(compass_axes.MIRRORS) == 24
    # Like compass_math::axesHandedness in the firmware
    assert compass_axes.handedness((1, 2, 3)) == 1
    assert compass_axes.handedness((2, -1, 3)) == 1
    assert compass_axes.handedness((2, 1, 3)) == -1
    assert compass_axes.handedness((1, 1, 3)) == 0


def test_remap_undoes_raw_of():
    for axes in compass_axes.SIGNED_PERMUTATIONS:
        assert compass_axes.remap(axes, compass_axes.raw_of(axes, (1.0, 2.0, 3.0))) == (1.0, 2.0, 3.0)
    assert compass_axes.remap((-2, 1, 3), (1.0, 2.0, 3.0)) == (-2.0, 1.0, 3.0)


@pytest.mark.parametrize("true_axes", [(2, -1, 3), (-1, -2, 3), (3, 1, 2), (1, -3, 2), (1, 2, 3)])
def test_finds_a_known_wrong_axis_map(true_axes: Axes):
    report = compass_axes.analyse(recording(true_axes))
    assert report.clear, report.problems
    best = report.ranking[0]
    assert best.axes == true_axes
    assert best.spread_deg < 1.5
    assert abs(best.mean_deg - compass_axes.EXPECTED_ANGLE_DEG) < 1.5
    assert report.ranking[1].spread_deg > 3 * best.spread_deg
    assert report.best_mirror is None
    lines = compass_axes.format_report(report)
    assert any(compass_axes.pins_line(true_axes) in line for line in lines)


def test_the_axes_of_the_firmware_now_are_reported_when_they_are_right():
    lines = compass_axes.format_report(compass_axes.analyse(recording((1, 2, 3))))
    assert (
        "✓ De assen kloppen al: constexpr int8_t MAG_AXES[3] = {1, 2, 3}; hoeft niet te veranderen." in lines
    )


def test_swinging_readings_are_left_out():
    samples = recording((2, -1, 3))
    rng = random.Random(7)
    # A child swings the communicator: |a| far from 1 g and an acceleration that points anywhere
    swings = [Sample(s.mag, (rng.uniform(-20, 20), rng.uniform(-20, 20), 15.0)) for s in samples[:200]]
    report = compass_axes.analyse(samples + swings)
    assert report.received == 600
    assert report.usable == 400
    assert report.ranking[0].axes == (2, -1, 3)


def test_standing_still_gives_no_answer():
    still = recording((2, -1, 3), max_tilt=2)
    report = compass_axes.analyse(still)
    assert not report.clear
    assert any("te weinig gekanteld" in p for p in report.problems)
    assert any("Voorlopig beste" in line for line in compass_axes.format_report(report))


def test_too_few_readings():
    report = compass_axes.analyse(recording((1, 2, 3), count=20))
    assert not report.clear
    assert report.ranking == []
    assert "te weinig bruikbare metingen" in report.problems[0]


def test_a_mirror_that_fits_better_is_reported():
    # One axis of the magnetometer with the opposite sign: no rotation fits, the mirror does
    report = compass_axes.analyse(recording((2, 1, 3)))
    assert report.best_mirror is not None
    assert report.best_mirror.axes == (2, 1, 3)
    assert not report.best_mirror.rotation
    assert any("spiegeling {+2, +1, +3}" in line for line in compass_axes.format_report(report))


def test_a_bad_calibration_is_reported_instead_of_axes():
    # A hard-iron offset left over (15 uT on x): the strength of the field varies while turning
    samples = [Sample((s.mag[0] + 15, s.mag[1], s.mag[2]), s.acc) for s in recording((1, 2, 3))]
    report = compass_axes.analyse(samples)
    assert not report.clear
    assert any("kalibreer het kompas opnieuw" in p for p in report.problems)
    assert report.field_spread > compass_axes.MAX_FIELD_SPREAD
    good = compass_axes.analyse(recording((1, 2, 3)))
    assert abs(good.field_ut - 49) < 1 and good.field_spread < 0.02


def test_sample_of_needs_the_whole_diagnosis():
    data: dict[str, object] = {"mag_x_ut": -45.1, "mag_y_ut": 17.6, "mag_z_ut": -7, "acc_x": 9.8, "acc_y": 0}
    assert compass_axes.sample_of(data) is None  # acc_z missing (older firmware)
    data["acc_z"] = 0.1
    assert compass_axes.sample_of(data) == Sample((-45.1, 17.6, -7.0), (9.8, 0.0, 0.1))
    data["acc_z"] = True
    assert compass_axes.sample_of(data) is None


def test_recording_round_trip_and_main_with_input(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    rows: list[tuple[float, dict[str, object]]] = []
    for i, s in enumerate(recording((-1, -2, 3))):
        data: dict[str, object] = {"heap": 200000, "heading_deg": 12.5}
        data.update(zip(compass_axes.MAG_KEYS, s.mag, strict=True))
        data.update(zip(compass_axes.ACC_KEYS, s.acc, strict=True))
        rows.append((i / 10, data))
    path = tmp_path / "assen.csv"
    compass_axes.write_recording(path, rows)
    assert compass_axes.read_recording(path)[0] == rows[0][1]
    assert asyncio.run(compass_axes.main(["--input", str(path)])) == 0
    out = capsys.readouterr().out
    assert "constexpr int8_t MAG_AXES[3] = {-1, -2, 3};" in out
    assert "Metingen: 400 ontvangen, 400 bruikbaar" in out


def test_main_without_diagnosis_asks_for_new_firmware(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    path = tmp_path / "oud.csv"
    compass_axes.write_recording(path, [(0.1, {"heap": 1, "accel_g": 1.0, "heading_deg": 300.0})])
    assert asyncio.run(compass_axes.main(["--input", str(path)])) == 1
    assert "firmware 0.6.2 of nieuwer" in capsys.readouterr().out


def test_arguments():
    with pytest.raises(SystemExit):
        compass_axes.parse_args([])  # no device and no --input
    with pytest.raises(SystemExit):
        compass_axes.parse_args(["firebeetle", "--seconds", "5"])
    assert compass_axes.parse_args(["firebeetle"]).seconds == 60
