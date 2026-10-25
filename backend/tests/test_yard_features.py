"""Yard features: CRUD and every row of the error code table for /play-area/yard-features (sprint 2)."""

import pytest
from sqlalchemy import func, select

from app.models.yard_feature import YardFeature
from tests.factories import POINT_OUTSIDE, make_play_area, make_yard_feature

API = "/api/v1/play-area/yard-features"
CHECK_INPUT = "Controleer de invoer"

POINT = {"type": "Point", "coordinates": [5.121, 52.0905]}
FAR_POINT = {"type": "Point", "coordinates": [POINT_OUTSIDE["lon"], POINT_OUTSIDE["lat"]]}
LINE = {"type": "LineString", "coordinates": [[5.1205, 52.0902], [5.1215, 52.0904], [5.122, 52.091]]}
SQUARE_SHED = {
    "type": "Polygon",
    "coordinates": [
        [[5.1205, 52.0902], [5.1207, 52.0902], [5.1207, 52.0903], [5.1205, 52.0903], [5.1205, 52.0902]]
    ],
}
BOW_TIE = {
    "type": "Polygon",
    "coordinates": [
        [[5.1205, 52.0902], [5.1207, 52.0903], [5.1207, 52.0902], [5.1205, 52.0903], [5.1205, 52.0902]]
    ],
}


async def count(db) -> int:
    return await db.scalar(select(func.count()).select_from(YardFeature))


# --- GET ------------------------------------------------------------------------------------------------


async def test_list_returns_the_features(client, db):
    play_area = await make_play_area(db)
    tree = await make_yard_feature(db, play_area, crown_radius_m=None)
    hedge = await make_yard_feature(
        db, play_area, kind="hedge", geometry=LINE, crown_radius_m=None, label="Haag"
    )
    body = (await client.get(API)).json()
    assert [(f["id"], f["kind"]) for f in body] == [(tree.id, "tree"), (hedge.id, "hedge")]
    # A tree without a stored crown radius reads as the default 2.5; other kinds have none
    assert (body[0]["crown_radius_m"], body[1]["crown_radius_m"]) == (2.5, None)
    assert body[1]["label"] == "Haag"


async def test_list_is_empty_on_a_fresh_install(client):
    assert (await client.get(API)).json() == []


async def test_features_appear_in_the_play_area(client, db):
    await make_yard_feature(db, await make_play_area(db))
    body = (await client.get("/api/v1/play-area")).json()
    assert [f["kind"] for f in body["yard_features"]] == ["tree"]


# --- POST -----------------------------------------------------------------------------------------------


async def test_create_a_tree_gets_the_default_crown(client, db):
    await make_play_area(db)
    response = await client.post(API, json={"kind": "tree", "geometry": POINT})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["kind"] == "tree"
    assert body["geometry"] == POINT
    assert (body["crown_radius_m"], body["needs_check"], body["source"], body["label"]) == (
        2.5,
        False,
        "user",
        None,
    )
    stored = await db.get(YardFeature, body["id"])
    assert stored.crown_radius_m == 2.5


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "tree", "geometry": POINT, "crown_radius_m": 6, "label": "Eik", "needs_check": True},
        {"kind": "fence", "geometry": LINE},
        {"kind": "shed", "geometry": SQUARE_SHED, "label": "Schuur"},
        # A drawing, not a target: outside the polygon is fine
        {"kind": "tree", "geometry": FAR_POINT},
    ],
    ids=["tree-all-fields", "line", "polygon", "outside-polygon"],
)
async def test_create_each_geometry(client, db, body):
    await make_play_area(db)
    response = await client.post(API, json=body)
    assert response.status_code == 201, response.text
    assert response.json()["geometry"]["type"] == body["geometry"]["type"]
    assert await count(db) == 1


async def test_create_without_boundary_is_409(client, db):
    """Error code table: POST /play-area/yard-features 409 - no polygon."""
    await make_play_area(db, boundary=None)
    response = await client.post(API, json={"kind": "tree", "geometry": POINT})
    assert response.status_code == 409
    assert response.json()["detail"] == "Teken eerst je speelveld"
    assert await count(db) == 0


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "path", "geometry": POINT},
        {"kind": "tree", "geometry": LINE},
        {"kind": "lawn", "geometry": LINE},
        {"kind": "hedge", "geometry": {"type": "LineString", "coordinates": [[5.12, 52.09]]}},
        {"kind": "tree", "geometry": POINT, "crown_radius_m": 0.4},
        {"kind": "tree", "geometry": POINT, "crown_radius_m": 15.5},
        {"kind": "shed", "geometry": SQUARE_SHED, "crown_radius_m": 3},
        {"kind": "rocket", "geometry": POINT},
        {"kind": "tree", "geometry": POINT, "source": "ai"},
    ],
    ids=[
        "point-for-line",
        "line-for-point",
        "line-for-polygon",
        "one-point-line",
        "crown-small",
        "crown-big",
        "crown-non-tree",
        "unknown-kind",
        "extra-field",
    ],
)
async def test_create_refuses_invalid_input_by_schema(client, db, body):
    """Error code table: 422 - geometry does not fit kind, crown radius outside 0.5-15 or for a non-tree."""
    await make_play_area(db)
    assert (await client.post(API, json=body)).status_code == 422
    assert await count(db) == 0


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ({"kind": "lawn", "geometry": BOW_TIE}, "snijdt zichzelf"),
        (
            {
                "kind": "hedge",
                "geometry": {"type": "LineString", "coordinates": [[5.12, 52.09], [5.12, 52.09]]},
            },
            "snijdt zichzelf",
        ),
        ({"kind": "garden", "geometry": {"type": "Polygon", "coordinates": []}}, "snijdt zichzelf"),
        (
            {
                "kind": "garden",
                "geometry": {"type": "Polygon", "coordinates": [[[5.12, 52.09], [5.13, 52.09]]]},
            },
            "niet bruikbaar",
        ),
        ({"kind": "tree", "geometry": {"type": "Point", "coordinates": [5.12, 95.0]}}, "wereldkaart"),
    ],
    ids=["bow-tie", "line-same-point", "polygon-no-ring", "polygon-two-points", "out-of-range"],
)
async def test_create_refuses_invalid_geometry(client, db, body, reason):
    """Error code table: 422 - invalid geometry (shapely `is_valid`), checked by the service."""
    await make_play_area(db)
    response = await client.post(API, json=body)
    assert response.status_code == 422, response.text
    assert response.json()["detail"].startswith(CHECK_INPUT)
    assert reason in response.json()["detail"]
    assert await count(db) == 0


# --- PATCH ----------------------------------------------------------------------------------------------


async def test_patch_moves_and_keeps_the_rest(client, db):
    feature = await make_yard_feature(db, await make_play_area(db), label="Eik", crown_radius_m=4)
    moved = {"type": "Point", "coordinates": [5.1212, 52.0907]}
    body = (await client.patch(f"{API}/{feature.id}", json={"geometry": moved})).json()
    assert (body["geometry"], body["label"], body["crown_radius_m"]) == (moved, "Eik", 4)


async def test_patch_label_null_clears_and_crown_null_is_the_default(client, db):
    feature = await make_yard_feature(db, await make_play_area(db), label="Eik", crown_radius_m=4)
    body = (await client.patch(f"{API}/{feature.id}", json={"label": None, "crown_radius_m": None})).json()
    assert (body["label"], body["crown_radius_m"]) == (None, 2.5)


async def test_patch_crown_and_needs_check(client, db):
    feature = await make_yard_feature(db, await make_play_area(db))
    body = (
        await client.patch(f"{API}/{feature.id}", json={"crown_radius_m": 7.5, "needs_check": True})
    ).json()
    assert (body["crown_radius_m"], body["needs_check"]) == (7.5, True)


async def test_lock_and_unlock(client, db):
    feature = await make_yard_feature(db, await make_play_area(db))
    assert (await client.get("/api/v1/play-area")).json()["yard_features"][0]["locked"] is False
    body = (await client.patch(f"{API}/{feature.id}", json={"locked": True})).json()
    assert body["locked"] is True
    body = (await client.patch(f"{API}/{feature.id}", json={"locked": False})).json()
    assert body["locked"] is False


async def test_patch_kind_with_the_same_geometry_type(client, db):
    feature = await make_yard_feature(
        db, await make_play_area(db), kind="hedge", geometry=LINE, crown_radius_m=None
    )
    body = (await client.patch(f"{API}/{feature.id}", json={"kind": "fence"})).json()
    assert (body["kind"], body["geometry"]) == ("fence", LINE)


async def test_patch_tree_to_shed_with_geometry_drops_the_crown(client, db):
    feature = await make_yard_feature(db, await make_play_area(db), crown_radius_m=5)
    response = await client.patch(f"{API}/{feature.id}", json={"kind": "shed", "geometry": SQUARE_SHED})
    assert response.status_code == 200, response.text
    assert response.json()["crown_radius_m"] is None
    stored = await db.get(YardFeature, feature.id)
    await db.refresh(stored)
    assert stored.crown_radius_m is None


async def test_patch_to_tree_gets_the_default_crown(client, db):
    feature = await make_yard_feature(
        db, await make_play_area(db), kind="shed", geometry=SQUARE_SHED, crown_radius_m=None
    )
    body = (await client.patch(f"{API}/{feature.id}", json={"kind": "tree", "geometry": POINT})).json()
    assert (body["kind"], body["crown_radius_m"]) == ("tree", 2.5)


@pytest.mark.parametrize(
    ("stored", "body"),
    [
        # A kind with another geometry type, without a new geometry (checked against the stored feature)
        ({}, {"kind": "hedge"}),
        ({"kind": "hedge", "geometry": LINE, "crown_radius_m": None}, {"kind": "tree"}),
        # A geometry that does not fit the stored kind
        ({}, {"geometry": LINE}),
        # A crown radius for a stored non-tree
        ({"kind": "hedge", "geometry": LINE, "crown_radius_m": None}, {"crown_radius_m": 3}),
        # Invalid geometry
        ({"kind": "lawn", "geometry": SQUARE_SHED, "crown_radius_m": None}, {"geometry": BOW_TIE}),
    ],
    ids=["kind-other-type", "line-to-tree", "geometry-other-type", "crown-non-tree", "bow-tie"],
)
async def test_patch_refuses_against_the_stored_feature(client, db, stored, body):
    """Error code table: PATCH 422 - as POST, also a kind with another geometry type without geometry."""
    feature = await make_yard_feature(db, await make_play_area(db), **stored)
    before = (feature.kind, feature.geometry, feature.crown_radius_m)
    response = await client.patch(f"{API}/{feature.id}", json=body)
    assert response.status_code == 422, response.text
    assert response.json()["detail"].startswith(CHECK_INPUT)
    await db.refresh(feature)
    assert (feature.kind, feature.geometry, feature.crown_radius_m) == before


@pytest.mark.parametrize(
    "body",
    [
        {"kind": None},
        {"geometry": None},
        {"needs_check": None},
        {"locked": None},
        {"label": ""},
        {"crown_radius_m": 20},
        {"kind": "path", "geometry": POINT},
        {"source": "ai"},
    ],
    ids=[
        "kind-null",
        "geometry-null",
        "needs-check-null",
        "locked-null",
        "empty-label",
        "crown-big",
        "kind-geometry",
        "extra",
    ],
)
async def test_patch_refuses_invalid_input_by_schema(client, db, body):
    feature = await make_yard_feature(db, await make_play_area(db))
    assert (await client.patch(f"{API}/{feature.id}", json=body)).status_code == 422


async def test_patch_unknown_feature_is_404(client, db):
    """Error code table: PATCH 404 - not found."""
    await make_play_area(db)
    response = await client.patch(f"{API}/999", json={"label": "x"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Niet gevonden"


# --- DELETE ---------------------------------------------------------------------------------------------


async def test_delete_removes_the_feature(client, db):
    feature = await make_yard_feature(db, await make_play_area(db))
    response = await client.delete(f"{API}/{feature.id}")
    assert (response.status_code, response.content) == (204, b"")
    assert await count(db) == 0


async def test_delete_unknown_feature_is_404(client, db):
    """Error code table: DELETE 404 - not found."""
    await make_play_area(db)
    response = await client.delete(f"{API}/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Niet gevonden"


async def test_feature_of_another_play_area_is_not_found(client, db):
    await make_play_area(db)
    stray = await make_yard_feature(db, await make_play_area(db, name="Ander"))
    assert (await client.patch(f"{API}/{stray.id}", json={"label": "x"})).status_code == 404
    assert (await client.delete(f"{API}/{stray.id}")).status_code == 404
    assert await count(db) == 1
