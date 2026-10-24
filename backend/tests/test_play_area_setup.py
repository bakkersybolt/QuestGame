"""The play area at startup (`ensure_play_area`) and the constraints of the play area tables."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models.play_area import Place, PlayArea
from app.services.play_area_setup import ensure_play_area
from tests.factories import make_place, make_play_area


async def test_ensure_creates_one_play_area_without_boundary(db):
    play_area = await ensure_play_area(db)
    assert play_area.name == "Speelveld"
    assert play_area.boundary is None
    assert (play_area.center_lat, play_area.center_lon) == (
        settings.DEFAULT_CENTER_LAT,
        settings.DEFAULT_CENTER_LON,
    )
    # SQL NULL, not the JSON value null, so `boundary IS NULL` finds it
    assert await db.scalar(select(PlayArea.id).where(PlayArea.boundary.is_(None))) == play_area.id
    again = await ensure_play_area(db)
    assert again.id == play_area.id
    assert await db.scalar(select(func.count()).select_from(PlayArea)) == 1


async def test_ensure_keeps_an_existing_play_area(db):
    existing = await make_play_area(db, name="Achtertuin")
    assert (await ensure_play_area(db)).id == existing.id


async def test_osm_id_is_unique_per_play_area(db):
    play_area = await make_play_area(db)
    await make_place(db, play_area, source="osm", kind="bench", osm_id="node/1")
    # Own places have no osm_id; NULL never counts as a duplicate
    await make_place(db, play_area)
    await make_place(db, play_area)
    with pytest.raises(IntegrityError):
        await make_place(db, play_area, source="osm", kind="bench", osm_id="node/1")
    await db.rollback()

    other = await make_play_area(db, boundary=None)
    await make_place(db, other, source="osm", kind="bench", osm_id="node/1")


async def test_deleting_the_play_area_deletes_its_places(db):
    play_area = await make_play_area(db)
    await make_place(db, play_area)
    await db.delete(play_area)
    await db.commit()
    assert (await db.scalars(select(Place))).all() == []
