"""Unit tests of the map engine: geometry, classify, overpass, extract, targets and the merge rules."""

import httpx
import pytest

from app.core.config import settings
from app.models.play_area import Place
from app.schemas.play_area import PlaceKind
from app.services import play_area_map
from app.services.http import ExternalServiceError
from app.services.play_area import get_play_area
from app.services.playfield import classify, overpass
from app.services.playfield.extract import Candidate, extract, layers_from_json, layers_to_json
from app.services.playfield.geometry import is_closed, join_rings, nearest_point, point_in_ring
from app.services.playfield.projection import LocalProjection
from app.services.playfield.render_svg import MapView, render_svg
from app.services.playfield.targets import propose_targets
from tests.factories import (
    MEENSCHARWEG_BASE,
    OVERPASS_MEENSCHARWEG,
    make_meenscharweg,
    meenscharweg_polygon,
)

PROJECTION = LocalProjection(*MEENSCHARWEG_BASE)


# --- geometry ----------------------------------------------------------------------------------------------


def test_join_rings_glues_pieces_in_any_direction():
    a = [(0.0, 0.0), (1.0, 0.0)]
    b = [(1.0, 1.0), (1.0, 0.0)]  # reversed
    c = [(1.0, 1.0), (0.0, 0.0)]
    (ring,) = join_rings([a, b, c])
    assert ring[0] == ring[-1] and len(ring) == 4


def test_point_in_ring_and_nearest_point():
    square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0), (0.0, 0.0)]
    assert point_in_ring((5, 5), square) and not point_in_ring((15, 5), square)
    point, d = nearest_point(square, (5, -3))
    assert point == pytest.approx((5, 0)) and d == pytest.approx(3)
    assert is_closed(square) and not is_closed(square[:3])


# --- classify ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tags", "cls"),
    [
        ({"natural": "water"}, "water"),
        ({"leisure": "playground"}, "playground"),
        ({"landuse": "forest"}, "wood"),
        ({"landuse": "meadow"}, "meadow"),
        ({"landuse": "residential"}, "residential"),
        ({"amenity": "parking"}, "paved"),
        ({"shop": "bakery"}, None),
    ],
)
def test_classify_area(tags, cls):
    assert classify.classify_area(tags) == cls


def test_poi_labels_water_by_name_others_with_name_in_quotes():
    assert classify.poi_label(classify.WATER, {"name": "De Kromme Sloot"}) == "De Kromme Sloot"
    assert classify.poi_label(classify.WATER, {}) == "Water"
    bench = classify.classify_poi({"amenity": "bench", "name": "Linde"})
    assert bench is not None and bench.kind is PlaceKind.BENCH
    assert classify.poi_label(bench, {"name": "Linde"}) == "Bankje 'Linde'"


# --- overpass ----------------------------------------------------------------------------------------------


def test_query_radius_uses_the_farthest_corner_or_the_circle():
    # The farthest corner of the polygon is ~72 m from the base: 72 * 1.4 + 10
    assert overpass.query_radius(meenscharweg_polygon(), MEENSCHARWEG_BASE, 50) == pytest.approx(111, abs=1)
    assert overpass.query_radius(meenscharweg_polygon(), MEENSCHARWEG_BASE, 150) == 220


def test_build_query_has_around_pivot_and_geom():
    query = overpass.build_query(52.98, 5.86, 111)
    assert "(around:111,52.98,5.86)" in query
    assert "is_in(52.98,5.86)" in query and "pivot" in query
    assert query.endswith("out geom;")


async def test_fetch_osm_falls_back_to_the_next_server(monkeypatch):
    monkeypatch.setattr(settings, "OVERPASS_URLS", ["https://a.test/api", "https://b.test/api"])
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        if request.url.host == "a.test":
            return httpx.Response(504)
        return httpx.Response(200, json=OVERPASS_MEENSCHARWEG)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        data = await overpass.fetch_osm(client, "q")
    assert seen == ["a.test", "b.test"] and data["elements"]


async def test_fetch_osm_raises_when_all_fail(monkeypatch):
    monkeypatch.setattr(settings, "OVERPASS_URLS", ["https://a.test/api", "https://b.test/api"])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "a.test":
            raise httpx.ReadTimeout("slow", request=request)
        return httpx.Response(200, json={"remark": "no elements"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ExternalServiceError):
            await overpass.fetch_osm(client, "q")


# --- extract and stored layers ---------------------------------------------------------------------------


def test_layers_survive_the_round_trip_through_wgs84():
    layers = extract(OVERPASS_MEENSCHARWEG, PROJECTION)
    stored = layers_to_json(layers, PROJECTION)
    assert stored["base_building_found"] is True
    assert all(set(b) == {"ring", "base"} for b in stored["buildings"])  # no tags of the neighbours
    back = layers_from_json(stored, PROJECTION)
    assert back.counts() == layers.counts()
    assert back.buildings[0].ring[0] == pytest.approx(layers.buildings[0].ring[0], abs=0.01)
    assert back.base_building is not None
    assert layers_from_json(None, PROJECTION).counts()["buildings"] == 0


def test_render_without_layers_still_draws_boundary_and_attribution():
    view = MapView(50, 40, [(-30, -30), (30, -30), (30, 30), (-30, 30)], "Test")
    svg = render_svg(layers_from_json(None, PROJECTION), view)
    assert "BASIS" in svg and "OpenStreetMap-bijdragers" in svg


# --- targets ------------------------------------------------------------------------------------------------


def _c(kind: PlaceKind, x: float, y: float, priority: int = 1, osm: str | None = None) -> Candidate:
    return Candidate(kind, kind.value, priority, x, y, osm_id=osm)


def test_propose_dedups_same_kind_within_3m_and_limits_water():
    candidates = [
        _c(PlaceKind.BENCH, 5, 0, osm="node/1"),
        _c(PlaceKind.BENCH, 6, 0, osm="node/2"),  # duplicate of node/1
        *[_c(PlaceKind.WATER, 0, -10 - 5 * i, osm=f"way/{i}") for i in range(5)],
    ]
    own = [Candidate(PlaceKind.TREE, "Eik", 0, 0, 20, place_id=1)]
    chosen = propose_targets(candidates, own, meenscharweg_polygon(), PROJECTION)
    assert [c.osm_id for c in chosen if c.kind is PlaceKind.BENCH] == ["node/1"]
    assert sum(c.kind is PlaceKind.WATER for c in chosen) == 3
    assert chosen == sorted(chosen, key=lambda c: c.distance)


def test_propose_keeps_own_targets_first_within_the_maximum():
    own = [Candidate(PlaceKind.TREE, f"Boom {i}", 0, 4 * i, 30, place_id=i) for i in range(3)]
    osm = [_c(PlaceKind.BENCH, 0, 1, osm="node/9")]
    chosen = propose_targets(osm, own, meenscharweg_polygon(), PROJECTION, max_targets=3)
    assert {c.place_id for c in chosen} == {0, 1, 2}


# --- merge rules (refresh_map) --------------------------------------------------------------------------


def _osm_answer(_: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=OVERPASS_MEENSCHARWEG)


async def _refresh(db):
    async with httpx.AsyncClient(transport=httpx.MockTransport(_osm_answer)) as client:
        return await play_area_map.refresh_map(db, client)


async def test_refresh_updates_unedited_and_leaves_edited_and_dismissed(db):
    play_area = await make_meenscharweg(db, with_yard=False)
    first = await _refresh(db)
    assert (first.added, first.updated, first.kept_edited) == (1, 0, 0)

    # Unedited, moved elsewhere by hand in the database: the refresh puts it back
    water = next(p for p in (await get_play_area(db)).places if p.osm_id == "way/86561237")
    water.lat += 0.0001
    await db.commit()
    second = await _refresh(db)
    assert (second.added, second.updated) == (0, 1)

    water = next(p for p in (await get_play_area(db)).places if p.osm_id == "way/86561237")
    water.name, water.user_edited = "Onze sloot", True
    await db.commit()
    third = await _refresh(db)
    assert (third.added, third.updated, third.kept_edited) == (0, 0, 1)
    assert next(p for p in (await get_play_area(db)).places if p.osm_id).name == "Onze sloot"

    water.dismissed, water.user_edited = True, False
    await db.commit()
    fourth = await _refresh(db)
    assert (fourth.added, fourth.updated, fourth.kept_edited) == (0, 0, 0)
    places = (await get_play_area(db)).places
    assert [p.osm_id for p in places] == ["way/86561237"] and places[0].dismissed
    assert play_area.id == places[0].play_area_id


async def test_refresh_does_not_add_more_than_the_maximum(db, monkeypatch):
    play_area = await make_meenscharweg(db, with_yard=False)
    lat, lon = MEENSCHARWEG_BASE
    db.add_all(
        Place(
            play_area_id=play_area.id,
            name=f"Eigen {i}",
            kind="custom",
            lat=lat + i * 1e-4,
            lon=lon,
            source="custom",
            osm_id=None,
            enabled=True,
        )
        for i in range(3)
    )
    await db.commit()
    monkeypatch.setattr(settings, "PLAYFIELD_MAX_TARGETS", 3)
    result = await _refresh(db)
    assert result.added == 0  # three own targets fill the proposal
