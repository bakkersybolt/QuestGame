"""tools/api_snapshot.py: the compass scenario against the app in-process (ASGI, fake broker), the shape
comparison, redaction and the error paths. No running server needed."""

import json
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import api_snapshot  # noqa: E402 - lives in tools/, found through the path above

from app.db.session import get_db  # noqa: E402
from app.iot.service import get_iot  # noqa: E402
from app.main import app  # noqa: E402

from .conftest import TEST_PASSWORD  # noqa: E402

SCENARIO = api_snapshot.ROOT / "tools" / "snapshots" / "compass.json"
FIXTURES_TS = api_snapshot.ROOT / "frontend" / "src" / "test" / "fixtures" / "compass.ts"


@pytest.fixture
def factory(session_maker, iot):
    """Clients on the app itself, with the in-memory database and the fake broker."""

    async def override_db() -> AsyncIterator[AsyncSession]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_iot] = lambda: iot
    yield lambda base_url: AsyncClient(transport=ASGITransport(app=app), base_url=base_url)
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_iot, None)


async def run(factory, scenario: dict[str, Any] | None = None, **kwargs: Any) -> list[api_snapshot.Result]:
    return await api_snapshot.run_scenario(
        scenario or api_snapshot.load_scenario(SCENARIO),
        "http://test/api/v1",
        kwargs.pop("password", TEST_PASSWORD),
        client_factory=factory,
        log=lambda _line: None,
        **kwargs,
    )


async def test_compass_scenario_runs_with_expected_statuses(factory, iot) -> None:
    results = await run(factory)
    assert [r.name for r in results if not r.status_ok] == []
    by_name = {r.name: r for r in results}
    assert by_name["test-quest"].body["place_name"] == "Snapshot-vijver"
    assert by_name["device-with-target"].body["compass"]["target"]["radius_m"] == 10
    assert by_name["test-quest-no-device"].status == 409
    # Teardown removed the device again
    assert any(call[0]["command"] == "deleteClient" for call in iot.broker.dynsec_calls[-1:])


async def test_compare_with_fixtures_finds_matches_and_differences(factory) -> None:
    results = await run(factory)
    by_name = {r.name: r for r in results}
    device = by_name["device-with-target"].body
    fixtures = {
        "deviceCompassNorth": {**device, "compass": {"mode": "north", "target": None}},
        "deviceCompassQuest": {**device, "extra": 1, "player_id": "1"},
        "testQuestPlaceGone": {"status": 404, "detail": "De plek bestaat niet (meer) of is verborgen"},
        "testQuestNoDevice": {"status": 409, "detail": "Een andere tekst"},
    }
    lines: list[str] = []
    assert api_snapshot.compare_all(results, fixtures, log=lines.append) is False
    text = "\n".join(lines)
    assert "klopt compass-north ↔ deviceCompassNorth" in text
    assert "$.extra: alleen in de fixture" in text
    assert "$.player_id: fixture string, backend number" in text
    assert "klopt test-quest-place-gone" in text
    assert "detail: fixture 'Een andere tekst'" in text
    assert "overgeslagen test-quest: fixture testQuestRead" in text


@pytest.mark.skipif(not api_snapshot.VITE_NODE.exists(), reason="frontend/node_modules ontbreekt")
async def test_compass_scenario_matches_the_ts_fixtures(factory) -> None:
    results = await run(factory)
    fixtures = api_snapshot.load_fixtures(FIXTURES_TS)
    assert "makeTargetTelemetryEvent" not in fixtures  # functions are left out
    lines: list[str] = []
    assert api_snapshot.compare_all(results, fixtures, log=lines.append), "\n".join(lines)


async def test_setup_without_broker_stops_with_a_hint(factory, iot) -> None:
    iot.broker.connected = False
    with pytest.raises(
        api_snapshot.SnapshotError, match="setup-stap 'device' gaf 503.*mosquitto.*--no-setup"
    ):
        await run(factory)


async def test_wrong_password_stops(factory) -> None:
    with pytest.raises(api_snapshot.SnapshotError, match="APP_PASSWORD klopt niet"):
        await run(factory, password="fout")


async def test_save_and_vars_feed_later_paths(factory) -> None:
    scenario = {
        "vars": {"name": "Erf"},
        "setup": [],
        "requests": [
            {"name": "me", "method": "GET", "path": "auth/me", "expect": 200, "save": {"role": "role"}},
            {"name": "anon", "method": "GET", "path": "player", "role": "anon", "expect": 401},
            {"name": "missing", "method": "GET", "path": "devices/{role}-{name}", "expect": 404},
        ],
    }
    results = await run(factory, scenario)
    assert [(r.status, r.status_ok) for r in results] == [(200, True), (401, True), (404, True)]
    assert results[2].path == "devices/admin-Erf"


async def test_a_run_step_starts_a_program_with_the_base_url(factory, tmp_path: Path) -> None:
    out = tmp_path / "ran.txt"
    script = "import sys, pathlib; pathlib.Path(sys.argv[1]).write_text(sys.argv[2])"
    scenario = {
        "setup": [{"name": "sim", "run": [sys.executable, "-c", script, str(out), "{base_url}/x"]}],
        "requests": [{"name": "me", "method": "GET", "path": "auth/me", "expect": 200}],
    }
    results = await run(factory, scenario)
    assert out.read_text() == "http://test/api/v1/x"
    assert results[0].status_ok


async def test_a_failing_or_slow_run_step_stops_the_setup(factory) -> None:
    failing = {"setup": [{"name": "sim", "run": [sys.executable, "-c", "raise SystemExit(3)"]}]}
    with pytest.raises(api_snapshot.SnapshotError, match="exitcode 3"):
        await run(factory, failing)
    sleep = [sys.executable, "-c", "import time; time.sleep(5)"]
    slow = {"setup": [{"name": "sim", "run": sleep, "timeout": 0.2}]}
    with pytest.raises(api_snapshot.SnapshotError, match="exitcode 124"):
        await run(factory, slow)


def test_a_run_step_not_in_requests(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"requests": [{"name": "sim", "run": ["true"]}]}))
    with pytest.raises(api_snapshot.SnapshotError, match="'run' alleen in setup/teardown"):
        api_snapshot.load_scenario(path)


def test_substitute_keeps_the_type_of_a_whole_variable() -> None:
    variables = {"place_id": 4, "device": "comm-1"}
    body = {"place_id": "{place_id}", "path": "devices/{device}/x", "list": ["{place_id}"]}
    assert api_snapshot.substitute(body, variables) == {
        "place_id": 4,
        "path": "devices/comm-1/x",
        "list": [4],
    }
    with pytest.raises(api_snapshot.SnapshotError, match="onbekende variabele"):
        api_snapshot.substitute("{nope}", variables)


def test_compare_shape_rules() -> None:
    assert api_snapshot.compare_shape({"a": 1, "b": None}, {"a": 2.5, "b": {"c": 1}}) == []
    assert api_snapshot.compare_shape([{"a": 1}], [{"a": "x"}]) == ["$[0].a: fixture number, backend string"]
    assert api_snapshot.compare_shape([], [{"a": 1}]) == []
    assert api_snapshot.compare_shape({"a": True}, {"a": 1}) == ["$.a: fixture boolean, backend number"]


def test_write_results_redacts_secrets(tmp_path: Path) -> None:
    result = api_snapshot.Result(
        "device",
        "POST",
        "devices",
        "admin",
        201,
        {"device_id": "x", "credentials": {"username": "x", "password": "geheim"}},
        [201],
        request_body={"password": "ook-geheim"},
    )
    api_snapshot.write_results([result], tmp_path)
    written = (tmp_path / "01-device.json").read_text(encoding="utf-8")
    assert "geheim" not in written
    assert json.loads(written)["body"]["credentials"] == {"username": "x", "password": "***"}
    assert json.loads((tmp_path / "summary.json").read_text())[0]["status_ok"] is True


def test_load_scenario_rejects_bad_steps(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"requests": [{"name": "x", "method": "GET", "path": "a", "role": "root"}]}))
    with pytest.raises(api_snapshot.SnapshotError, match="rol moet"):
        api_snapshot.load_scenario(path)
    path.write_text(json.dumps({"requests": [{"name": "x", "method": "GET"}]}))
    with pytest.raises(api_snapshot.SnapshotError, match="mist path"):
        api_snapshot.load_scenario(path)


def test_main_reports_a_bad_scenario(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"requests": [{"name": "x"}]}))
    assert api_snapshot.main([str(path)]) == 1
    assert "Gestopt" in capsys.readouterr().err


def test_load_fixtures_reads_a_json_object(tmp_path: Path) -> None:
    path = tmp_path / "fixtures.json"
    path.write_text(json.dumps({"deviceCompassOff": {"mode": "off"}}))
    assert api_snapshot.load_fixtures(path) == {"deviceCompassOff": {"mode": "off"}}
    path.write_text("[1]")
    with pytest.raises(api_snapshot.SnapshotError, match="JSON-object"):
        api_snapshot.load_fixtures(path)
