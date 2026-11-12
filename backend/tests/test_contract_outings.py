"""Contract of GET /api/v1/outings, GET /api/v1/outings/{id} and POST /api/v1/outings/{id}/evaluate (owner:
track A): the answers and the rows of the error code table (404, 409, 422). `evaluate_outing` (track B) is
replaced by `FakeEvaluation` from test_log_sync.py."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app.main import app
from app.models.outing import OutingStatus
from app.models.quest import Quest
from app.schemas.outing import OutingList, OutingRead
from app.services import evaluation
from app.services.weather import weather_client
from tests.factories import load_log_chunks, make_device, make_linked_player, make_outing
from tests.test_log_sync import FakeEvaluation, OpenMeteo, send_all


@pytest.fixture
def fake_eval(monkeypatch) -> FakeEvaluation:
    fake = FakeEvaluation()
    monkeypatch.setattr(evaluation, "evaluate_outing", fake)
    return fake


@pytest.fixture(autouse=True)
def offline_weather() -> Iterator[None]:
    weather_client.reset()
    weather_client.transport = httpx.MockTransport(OpenMeteo())
    yield
    weather_client.transport = None
    weather_client.reset()


ENDPOINTS = [
    ("GET", "/api/v1/outings"),
    ("GET", "/api/v1/outings/1"),
    ("POST", "/api/v1/outings/1/evaluate"),
]
NOT_FOUND = "Dit rondje bestaat niet meer"
RECEIVING = "Dit rondje loopt nog. Wacht tot alle stukken binnen zijn"


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_player_gets_403(player_client, method, path):
    response = await player_client.request(method, path)
    assert response.status_code == 403
    assert response.json()["detail"] == "Dit mag alleen de beheerder"


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_endpoint_needs_the_cookie(anon_client, method, path):
    response = await anon_client.request(method, path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


@pytest.mark.parametrize("query", ["limit=101", "limit=0", "offset=-1"])
async def test_list_refuses_invalid_paging_with_422(client, query):
    assert (await client.get(f"/api/v1/outings?{query}")).status_code == 422


async def test_list_is_empty_without_outings(client):
    response = await client.get("/api/v1/outings")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


async def test_list_newest_first_with_paging_and_filter(client, db):
    player, device = await make_linked_player(db)
    other = await make_device(db, "comm-2", name="Reserve")
    base = datetime(2026, 11, 7, 14, 10, tzinfo=UTC)

    quest = await db.scalar(select(Quest))
    evaluated = await make_outing(db, device, quest=quest)
    same_start = await make_outing(db, device, status=OutingStatus.CLOSED, result=None)
    receiving = await make_outing(
        db, device, status=OutingStatus.RECEIVING, started_at=base + timedelta(hours=1)
    )
    older = await make_outing(
        db, other, result=None, status=OutingStatus.CLOSED, started_at=base - timedelta(days=1)
    )

    data = OutingList.model_validate((await client.get("/api/v1/outings")).json())
    assert data.total == 4
    assert [item.id for item in data.items] == [receiving.id, same_start.id, evaluated.id, older.id]
    first = data.items[2]
    assert (first.device_id, first.device_name, first.quest_type) == ("comm-1", device.name, "run_intervals")
    assert (first.run_count, first.passed, first.energy_gained, first.outdoor_seconds) == (3, True, 30, 720)
    assert first.fraction == 1.0
    assert data.items[0].ended_at is None and data.items[0].run_count is None
    assert data.items[1].quest_type is None

    page = OutingList.model_validate((await client.get("/api/v1/outings?limit=2&offset=1")).json())
    assert (page.total, [i.id for i in page.items]) == (4, [same_start.id, evaluated.id])
    filtered = OutingList.model_validate((await client.get("/api/v1/outings?device=comm-2")).json())
    assert (filtered.total, [i.id for i in filtered.items]) == (1, [older.id])
    assert (await client.get("/api/v1/outings?device=unknown")).json() == {"items": [], "total": 0}


async def test_get_unknown_outing_is_404(client):
    response = await client.get("/api/v1/outings/999")
    assert response.status_code == 404
    assert response.json()["detail"] == NOT_FOUND


async def test_get_evaluated_outing(client, db):

    _, device = await make_linked_player(db)
    quest = await db.scalar(select(Quest))
    outing = await make_outing(db, device, quest=quest)
    data = OutingRead.model_validate((await client.get(f"/api/v1/outings/{outing.id}")).json())
    assert data.status == OutingStatus.EVALUATED
    assert data.quest is not None and data.quest.id == quest.id
    assert data.result is not None and [r.duration_s for r in data.result.runs] == [22, 22, 22]
    assert len(data.timeline) == 12
    assert data.chunks_received == 0  # no log session


async def test_evaluate_unknown_outing_is_404(client):
    response = await client.post("/api/v1/outings/999/evaluate")
    assert response.status_code == 404
    assert response.json()["detail"] == NOT_FOUND


async def test_evaluate_a_receiving_outing_is_409(client, db, fake_eval):
    device = await make_device(db)
    outing = await make_outing(db, device, status=OutingStatus.RECEIVING)
    response = await client.post(f"/api/v1/outings/{outing.id}/evaluate")
    assert response.status_code == 409
    assert response.json()["detail"] == RECEIVING
    assert fake_eval.calls == []


async def test_evaluate_measures_again_without_first_time(client, db, iot, fake_eval):
    player, device = await make_linked_player(db)
    await send_all(db, iot, device, load_log_chunks("one_run"))
    [(outing_id, first, first_time)] = fake_eval.calls
    assert first_time is True
    energy = player.comm_energy

    response = await client.post(f"/api/v1/outings/{outing_id}/evaluate")
    assert response.status_code == 200, response.text
    data = OutingRead.model_validate(response.json())
    (_, again, first_time) = fake_eval.calls[-1]
    assert first_time is False
    assert again == first  # the same chunks give the same measurement
    assert data.status == OutingStatus.EVALUATED
    assert data.chunks_received == 4
    assert data.result is not None and data.result.outdoor_seconds == 240
    await db.refresh(player)
    assert player.comm_energy == energy


async def test_get_receiving_outing_counts_its_chunks(client, db, iot, fake_eval):
    _, device = await make_linked_player(db)
    await send_all(db, iot, device, load_log_chunks("afternoon")[:14])
    items = (await client.get("/api/v1/outings")).json()["items"]
    data = OutingRead.model_validate((await client.get(f"/api/v1/outings/{items[0]['id']}")).json())
    assert (data.status, data.result, data.timeline, data.chunks_received) == (
        OutingStatus.RECEIVING,
        None,
        [],
        4,
    )


def test_openapi_documents_the_error_codes():
    paths = app.openapi()["paths"]
    listing = paths["/api/v1/outings"]["get"]
    detail = paths["/api/v1/outings/{outing_id}"]["get"]["responses"]
    evaluate = paths["/api/v1/outings/{outing_id}/evaluate"]["post"]["responses"]
    assert {"200", "422"} <= set(listing["responses"])
    assert {"200", "404"} <= set(detail)
    assert {"200", "404", "409"} <= set(evaluate)
    assert "501" not in set(listing["responses"]) | set(detail) | set(evaluate)
    parameters = {p["name"]: p for p in listing["parameters"]}
    assert parameters["limit"]["schema"]["maximum"] == 100
    assert parameters["limit"]["schema"]["default"] == 20
    assert set(parameters) == {"limit", "offset", "device"}


def test_openapi_schemas_of_the_answers():
    schemas = app.openapi()["components"]["schemas"]
    assert set(schemas["OutingList"]["properties"]) == {"items", "total"}
    assert {"result", "timeline", "chunks_received", "quest"} <= set(schemas["OutingRead"]["properties"])
    assert schemas["OutingStatus"]["enum"] == ["receiving", "closed", "evaluated"]
    assert set(schemas["Requirement"]["enum"]) == {
        "runs",
        "still_seconds",
        "outdoor_seconds",
        "target_distance_m",
    }
