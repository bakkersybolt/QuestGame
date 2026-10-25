"""Yard features: parts from the fixed palette that the admin puts on the aerial photo.

- Adding needs a boundary (NoBoundaryError, 409), but a feature may lie outside it: it is a drawing, not a
  target.
- The geometry type always fits the kind (`YARD_GEOMETRY`), also after a PATCH that only changes the kind.
- The geometry is valid (shapely `is_valid`): a line has at least 2 different points, a polygon does not
  cross itself.
- Only a tree has a crown radius (default 2.5 m); changing the kind away from tree clears it.
"""

from typing import Any

import shapely.geometry
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.yard_feature import YardFeature
from app.schemas.yard_feature import (
    DEFAULT_CROWN_RADIUS_M,
    YARD_GEOMETRY,
    YardKind,
    YardSource,
    check_kind_geometry,
)
from app.services.play_area import NoBoundaryError, get_play_area


class InvalidYardFeatureError(ValueError):
    """The geometry does not fit the kind or is not valid, or a crown radius for a non-tree (422)."""


class YardFeatureNotFoundError(Exception):
    """No yard feature with this id in the play area (404)."""


def validate_geometry(geometry: dict[str, Any]) -> dict[str, Any]:
    """The geometry if shapely finds it valid; InvalidYardFeatureError otherwise."""
    try:
        shape = shapely.geometry.shape(geometry)
    except (ValueError, TypeError, IndexError, AttributeError) as exc:
        raise InvalidYardFeatureError("de geometrie is niet bruikbaar") from exc
    if shape.is_empty or not shape.is_valid:
        raise InvalidYardFeatureError("de geometrie snijdt zichzelf of heeft te weinig punten")
    for lon, lat in shapely.get_coordinates(shape):
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise InvalidYardFeatureError("de geometrie heeft een punt buiten de wereldkaart")
    return geometry


def _check(kind: YardKind, geometry: dict[str, Any], crown_radius_m: float | None) -> None:
    try:
        check_kind_geometry(kind, geometry["type"], crown_radius_m)
    except ValueError as exc:
        raise InvalidYardFeatureError(str(exc)) from exc
    validate_geometry(geometry)


async def list_yard_features(session: AsyncSession) -> list[YardFeature]:
    return list((await get_play_area(session)).yard_features)


async def create_yard_feature(session: AsyncSession, data: dict[str, Any]) -> YardFeature:
    """`data` from `YardFeatureCreate.model_dump(mode="json")`."""
    play_area = await get_play_area(session)
    if play_area.boundary is None:
        raise NoBoundaryError
    kind = YardKind(data["kind"])
    crown = data.get("crown_radius_m")
    _check(kind, data["geometry"], crown)
    if kind is YardKind.TREE and crown is None:
        crown = DEFAULT_CROWN_RADIUS_M
    feature = YardFeature(
        play_area_id=play_area.id,
        kind=kind.value,
        geometry=data["geometry"],
        label=data.get("label"),
        crown_radius_m=crown,
        needs_check=bool(data.get("needs_check", False)),
        locked=bool(data.get("locked", False)),
        source=YardSource.USER.value,
    )
    session.add(feature)
    await session.commit()
    await session.refresh(feature)
    return feature


async def _get(session: AsyncSession, feature_id: int) -> YardFeature:
    play_area = await get_play_area(session)
    feature = next((f for f in play_area.yard_features if f.id == feature_id), None)
    if feature is None:
        raise YardFeatureNotFoundError
    return feature


async def update_yard_feature(session: AsyncSession, feature_id: int, changes: dict[str, Any]) -> YardFeature:
    """PATCH semantics (`exclude_unset`): left out = unchanged, `label: None` clears, `crown_radius_m: None`
    = the default 2.5 (only for a tree), `geometry` replaces the whole geometry. A kind with another
    geometry type needs a new geometry."""
    feature = await _get(session, feature_id)
    kind = YardKind(changes.get("kind", feature.kind))
    geometry = changes.get("geometry", feature.geometry)
    if kind is not YardKind.TREE:
        if changes.get("crown_radius_m") is not None:
            raise InvalidYardFeatureError("alleen een boom heeft een kroonstraal")
        crown = None
    elif "crown_radius_m" in changes:
        crown = changes["crown_radius_m"] or DEFAULT_CROWN_RADIUS_M
    else:
        crown = feature.crown_radius_m or DEFAULT_CROWN_RADIUS_M
    if YARD_GEOMETRY[kind] != geometry["type"]:
        raise InvalidYardFeatureError(f"{kind.value} hoort een {YARD_GEOMETRY[kind]} te zijn")
    if "geometry" in changes:
        validate_geometry(geometry)

    feature.kind = kind.value
    feature.geometry = geometry
    feature.crown_radius_m = crown
    if "label" in changes:
        feature.label = changes["label"]
    if "needs_check" in changes:
        feature.needs_check = changes["needs_check"]
    if "locked" in changes:
        feature.locked = changes["locked"]
    await session.commit()
    await session.refresh(feature)
    return feature


async def delete_yard_feature(session: AsyncSession, feature_id: int) -> None:
    feature = await _get(session, feature_id)
    await session.delete(feature)
    await session.commit()
