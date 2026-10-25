"""Golden tests of the map engine on the Meenscharweg 39 fixtures (brainstorm `make_map.py` output).

The play area is `meenscharweg_polygon()` with the yard and own targets of erf.geojson; Overpass answers
`osm_raw.json` via `mock_http`.
"""

import logging
import re
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import httpx
import pytest

from app.schemas.play_area import PlaceKind
from app.services import play_area_map
from app.services.play_area import get_play_area
from app.services.playfield.extract import Candidate, extract
from app.services.playfield.geometry import bbox
from app.services.playfield.projection import LocalProjection
from app.services.playfield.targets import propose_targets
from app.services.playfield.yard import load_yard
from tests.factories import (
    ERF_POI_KINDS,
    MEENSCHARWEG_BASE,
    OVERPASS_MEENSCHARWEG,
    _offset,
    load_fixture,
    make_meenscharweg,
)

DUTCH_TO_ENGLISH = {"N": "N", "NO": "NE", "O": "E", "ZO": "SE", "Z": "S", "ZW": "SW", "W": "W", "NW": "NW"}
SVG_NS = "{http://www.w3.org/2000/svg}"
EMOJI = re.compile("[\U0001f300-\U0001faff☀-➿]")


def expected_pois() -> list[dict]:
    pois = load_fixture("expected_playfield.json")["pois"]
    for p in pois:
        p["kind"] = "water" if p["type"] == "water" else ERF_POI_KINDS[p["type"]]
    return pois


@pytest.fixture
async def refreshed(db):
    """The refresh with its own mocked client (the route goes through mock_http in test_flow_map)."""
    await make_meenscharweg(db)
    result = await play_area_map.refresh_map(db, httpx.AsyncClient(transport=httpx.MockTransport(_osm)))
    return result


def _osm(_: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=OVERPASS_MEENSCHARWEG)


async def test_base_building_is_found(db, refreshed):
    assert refreshed.base_found is True
    play_area = await get_play_area(db)
    assert play_area.map_layers["base_building_found"] is True
    assert refreshed.added == 1  # only the water from OSM; the rest are own targets


async def test_the_ten_targets_come_back(db, refreshed):
    playfield = await play_area_map.playfield(db)
    expected = expected_pois()
    assert len(playfield.pois) == len(expected) == 10
    for got, want in zip(playfield.pois, expected, strict=True):
        assert got.id == want["id"]
        assert got.label == want["label"]
        assert got.kind.value == want["kind"]
        assert got.distance_m == pytest.approx(want["distance_m"], abs=0.5)
        assert got.direction.value == DUTCH_TO_ENGLISH[want["direction"]]
        assert got.source.value == ("osm" if want["source"] == "osm" else "custom")
        assert got.osm_id == want["osm_id"]


async def test_counts_are_equal(db, refreshed):
    playfield = await play_area_map.playfield(db)
    assert playfield.counts.model_dump() == load_fixture("expected_playfield.json")["counts"]
    assert playfield.attribution == "© OpenStreetMap-bijdragers (ODbL)"
    assert playfield.circle.radius_m == 50 and playfield.circle.warning_radius_m == 40


def _small_polygon() -> dict:
    """10 x 10 m around the base: the water (32.5 m south) falls outside."""
    corners = [(-5, -5), (5, -5), (5, 5), (-5, 5), (-5, -5)]
    return {"type": "Polygon", "coordinates": [[_offset(MEENSCHARWEG_BASE, x, y) for x, y in corners]]}


def test_no_target_outside_the_polygon():
    projection = LocalProjection(*MEENSCHARWEG_BASE)
    layers = extract(OVERPASS_MEENSCHARWEG, projection)
    assert any(c.kind is PlaceKind.WATER for c in layers.candidates)
    own = [Candidate(PlaceKind.TREE, "Ver weg", 0, 30.0, 0.0, place_id=1)]
    assert propose_targets(layers.candidates, own, _small_polygon(), projection) == []


def text_positions(root: ET.Element) -> list[tuple[str, float, float]]:
    """Every <text> with its absolute position (adds the translate of a parent <g>)."""
    out = []
    for group in root.iter():
        offset = (0.0, 0.0)
        match = re.match(r"translate\(([-\d.]+) ([-\d.]+)\)", group.attrib.get("transform", ""))
        if group.tag == f"{SVG_NS}g" and match:
            offset = (float(match[1]), float(match[2]))
        children = [group] if group.tag == f"{SVG_NS}text" else list(group.findall(f"{SVG_NS}text"))
        if group.tag == f"{SVG_NS}text" or not children:
            continue
        for text in children:
            x = float(text.attrib.get("x", 0)) + offset[0]
            y = float(text.attrib.get("y", 0)) + offset[1]
            out.append((text.text or "", x, y))
    return out


async def test_no_label_or_target_on_neighbour_buildings(db, refreshed):
    root = ET.fromstring(await play_area_map.map_svg(db))
    layers = play_area_map.load_layers(await get_play_area(db))
    neighbours = [bbox(b.ring) for b in layers.buildings if not b.base and not b.own]
    assert neighbours, "the fixture has neighbour buildings"
    texts = text_positions(root)
    assert len(texts) == len(list(root.iter(f"{SVG_NS}text")))
    for label, x, y in texts:
        assert not any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in neighbours), label
    buildings = {
        f"way/{e['id']}" for e in OVERPASS_MEENSCHARWEG["elements"] if "building" in e.get("tags", {})
    }
    osm_layers = extract(OVERPASS_MEENSCHARWEG, LocalProjection(*MEENSCHARWEG_BASE))
    assert buildings and not buildings & {c.osm_id for c in osm_layers.candidates}


async def test_svg_is_valid_and_self_contained(db, refreshed):
    svg = await play_area_map.map_svg(db)
    root = ET.fromstring(svg)
    texts = [t.text or "" for t in root.iter(f"{SVG_NS}text")]
    assert "© OpenStreetMap-bijdragers (ODbL)" in texts
    assert "GRENS · 50 m" in texts
    assert {str(n) for n in range(1, 11)} <= set(texts)
    assert not EMOJI.search(svg)
    assert "@import" not in svg and "url(http" not in svg and "fonts.googleapis" not in svg


def test_unknown_yard_kind_logs_a_warning(caplog):
    projection = LocalProjection(*MEENSCHARWEG_BASE)
    feature = SimpleNamespace(
        kind="volcano", geometry={"type": "Point", "coordinates": [5.86, 52.98]}, crown_radius_m=None
    )
    with caplog.at_level(logging.WARNING):
        layers = load_yard([feature], projection)
    assert layers.counts() == {"buildings": 0, "roads": 0, "paths": 0, "waterways": 0, "trees": 0}
    assert "volcano" in caplog.text
