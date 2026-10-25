"""The game map flow through the API: save the polygon -> "Voorstel maken" -> rename a target -> again ->
the renamed target stays -> `map.svg` and `playfield.json`. Overpass answers `osm_raw.json` (`mock_http`)."""

import httpx
from sqlalchemy import select

from app.models.play_area import Place
from tests.factories import MEENSCHARWEG_BASE, OVERPASS_MEENSCHARWEG, meenscharweg_polygon

PLAY_AREA = "/api/v1/play-area"


async def test_flow_map(client, db, mock_http):
    overpass = mock_http(lambda _: httpx.Response(200, json=OVERPASS_MEENSCHARWEG))

    response = await client.put(PLAY_AREA, json={"name": "Speelveld", "boundary": meenscharweg_polygon()})
    assert response.status_code == 200, response.text

    first = await client.post(f"{PLAY_AREA}/map/refresh")
    assert first.status_code == 200, first.text
    assert first.json()["added"] == 1 and first.json()["layer_counts"]["buildings"] == 4
    assert len(overpass) == 1
    lat, lon = MEENSCHARWEG_BASE
    assert f"{lat:.2f}" in overpass[0].content.decode().replace("%2C", ",")  # around the base

    water = await db.scalar(select(Place).where(Place.osm_id == "way/86561237"))
    assert water is not None and water.name == "Water"
    water.name, water.user_edited = "Onze sloot", True  # renamed (via the DB; the PATCH is track B)
    await db.commit()

    second = await client.post(f"{PLAY_AREA}/map/refresh")
    assert second.status_code == 200
    assert (second.json()["added"], second.json()["kept_edited"]) == (0, 1)
    await db.refresh(water)
    assert water.name == "Onze sloot"

    svg = await client.get(f"{PLAY_AREA}/map.svg")
    assert svg.status_code == 200 and "<svg" in svg.text
    playfield = await client.get(f"{PLAY_AREA}/playfield.json")
    assert playfield.status_code == 200
    assert [p["label"] for p in playfield.json()["pois"]] == ["Onze sloot"]
    play_area = (await client.get(PLAY_AREA)).json()
    assert play_area["has_map_layers"] is True and play_area["base"]["found"] is True
