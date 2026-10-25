"""`playfield.json`: the play field for the AI and later the controller (format of the brainstorm, see
`app/schemas/playfield.py`). Only enabled targets, with the numbers, distances and directions of the shared
display rules (`build_play_area_read`)."""

import datetime

from app.schemas.play_area import PlayAreaRead
from app.schemas.playfield import LatLon, Playfield, PlayfieldCircle, PlayfieldCounts, PlayfieldTarget
from app.services.playfield.extract import MapLayers
from app.services.playfield.projection import circle_polygon
from app.services.playfield.render_svg import ATTRIBUTION


def build_playfield(read: PlayAreaRead, layers: MapLayers, generated: datetime.date) -> Playfield:
    """`read` needs a boundary; `layers` = `load_layers` (OSM + yard), for the counts."""
    if read.boundary is None:
        raise ValueError("play area without boundary")
    center = LatLon(lat=read.base.lat, lon=read.base.lon)
    targets = [
        PlayfieldTarget(
            id=p.number,
            place_id=p.id,
            kind=p.kind,
            label=p.name,
            lat=round(p.lat, 7),
            lon=round(p.lon, 7),
            distance_m=p.distance_m,
            direction=p.direction,
            bearing_deg=p.bearing_deg,
            source=p.source,
            osm_id=p.osm_id,
        )
        for p in read.places
        if p.enabled and p.number is not None
    ]
    return Playfield(
        address=read.address,
        center=center,
        radius_m=read.radius_m,
        warning_radius_m=read.warning_radius_m,
        boundary=circle_polygon((center.lat, center.lon), read.radius_m),
        boundary_polygon=read.boundary,
        circle=PlayfieldCircle(center=center, radius_m=read.radius_m, warning_radius_m=read.warning_radius_m),
        base_building_found=read.base.found,
        counts=PlayfieldCounts(**layers.counts()),
        pois=targets,
        generated=generated.isoformat(),
        attribution=ATTRIBUTION,
    )
