"""The shared response builders and the input schemas of sprint 2 (fundament): numbering, base, yard features,
and the validation that needs no database."""

import pytest
from pydantic import ValidationError

from app.schemas.play_area import PlaceUpdate, PlayAreaUpdate
from app.schemas.yard_feature import YARD_GEOMETRY, YardFeatureCreate, YardFeatureUpdate, YardKind
from app.services.play_area import build_play_area_read, get_play_area, resolve_base
from tests.factories import (
    MEENSCHARWEG_BASE,
    SQUARE_CENTER,
    make_meenscharweg,
    make_play_area,
    make_yard_feature,
)

POINT = {"type": "Point", "coordinates": [5.1, 52.0]}
LINE = {"type": "LineString", "coordinates": [[5.1, 52.0], [5.2, 52.1]]}
POLYGON = {"type": "Polygon", "coordinates": [[[5.1, 52.0], [5.2, 52.0], [5.2, 52.1], [5.1, 52.0]]]}
BY_TYPE = {"Point": POINT, "LineString": LINE, "Polygon": POLYGON}


async def test_base_is_base_point_else_centroid_else_center(db):
    play_area = await make_play_area(db, boundary=None)
    assert resolve_base(play_area) == (play_area.center_lat, play_area.center_lon)
    play_area = await make_play_area(db)
    assert resolve_base(play_area) == pytest.approx((SQUARE_CENTER["lat"], SQUARE_CENTER["lon"]))
    play_area.base_lat, play_area.base_lon = 52.09, 5.121
    assert resolve_base(play_area) == (52.09, 5.121)


async def test_meenscharweg_read_numbers_the_yard_targets_by_distance(db):
    await make_meenscharweg(db)
    read = build_play_area_read(await get_play_area(db))
    assert (read.base.lat, read.base.lon, read.base.found) == (*MEENSCHARWEG_BASE, False)
    assert read.address == "Meenscharweg 39, 8467SC Vegelinsoord"
    assert [p.number for p in read.places] == list(range(1, 10))
    first = read.places[0]
    assert (first.name, first.distance_m, first.direction, first.bearing_deg) == (
        "Tuinhuisje of terras",
        15.7,
        "SE",
        148,
    )
    assert len(read.yard_features) == 31


async def test_base_found_comes_from_the_map_layers(db):
    play_area = await make_play_area(db)
    play_area.map_layers = {"base_building_found": True, "buildings": []}
    await db.commit()
    read = build_play_area_read(await get_play_area(db))
    assert (read.base.found, read.has_map_layers) == (True, True)


async def test_tree_without_crown_radius_reads_the_default(client, db):
    play_area = await make_play_area(db)
    await make_yard_feature(db, play_area, crown_radius_m=None)
    await make_yard_feature(db, play_area, kind="path", geometry=LINE, crown_radius_m=None, label="Oprit")
    body = (await client.get("/api/v1/play-area")).json()
    assert [(f["kind"], f["crown_radius_m"], f["label"]) for f in body["yard_features"]] == [
        ("tree", 2.5, None),
        ("path", None, "Oprit"),
    ]


@pytest.mark.parametrize("kind", list(YardKind))
def test_every_kind_takes_only_its_geometry(kind):
    for geometry_type, geometry in BY_TYPE.items():
        body = {"kind": kind, "geometry": geometry}
        if geometry_type == YARD_GEOMETRY[kind]:
            YardFeatureCreate.model_validate(body)
        else:
            with pytest.raises(ValidationError):
                YardFeatureCreate.model_validate(body)


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "path", "geometry": LINE, "crown_radius_m": 2},
        {"kind": "tree", "geometry": POINT, "crown_radius_m": 0.4},
        {"kind": "tree", "geometry": POINT, "crown_radius_m": 15.1},
        {"kind": "path", "geometry": {"type": "LineString", "coordinates": [[5.1, 52.0]]}},
        {"kind": "tree", "geometry": POINT, "source": "ai"},
    ],
    ids=["crown-not-tree", "crown-small", "crown-large", "one-point-line", "source"],
)
def test_yard_create_refuses(body):
    with pytest.raises(ValidationError):
        YardFeatureCreate.model_validate(body)


def test_yard_update_semantics():
    assert YardFeatureUpdate.model_validate({"label": None}).model_dump(exclude_unset=True) == {"label": None}
    for body in (
        {"kind": None},
        {"geometry": None},
        {"needs_check": None},
        {"kind": "path", "geometry": POINT},
    ):
        with pytest.raises(ValidationError):
            YardFeatureUpdate.model_validate(body)


@pytest.mark.parametrize(
    "body",
    [
        {"base_lat": 52.1},
        {"base_lat": 52.1, "base_lon": None},
        {"radius_m": 19},
        {"radius_m": 151},
        {"warning_margin_m": 0},
        {"radius_m": 30, "warning_margin_m": 30},
        {"radius_m": None},
        {"boundary": None},
    ],
)
def test_play_area_update_refuses(body):
    with pytest.raises(ValidationError):
        PlayAreaUpdate.model_validate(body)


def test_play_area_update_clears_the_base_with_two_nulls():
    update = PlayAreaUpdate.model_validate({"base_lat": None, "base_lon": None})
    assert update.model_dump(exclude_unset=True) == {"base_lat": None, "base_lon": None}


def test_place_update_moves_only_with_both_coordinates():
    assert PlaceUpdate.model_validate({"lat": 52.0, "lon": 5.1, "kind": "bench"}).kind == "bench"
    with pytest.raises(ValidationError):
        PlaceUpdate.model_validate({"lon": 5.1})
