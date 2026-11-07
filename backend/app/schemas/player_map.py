"""The map for the player (#11, GET /player-map): places without address or coordinates."""

from pydantic import BaseModel, Field

from app.schemas.play_area import CompassDirection, PlaceKind


class PlayerMapPlace(BaseModel):
    number: int = Field(description="Hetzelfde nummer als op de kaart (map.svg)")
    name: str
    kind: PlaceKind
    distance_m: float = Field(description="Afstand vanaf de basis in meters, 1 decimaal")
    direction: CompassDirection


class PlayerMapRead(BaseModel):
    base_label: str = Field(description="'Jouw basis'")
    places: list[PlayerMapPlace]
    overzij_color: int = Field(
        ge=0, le=100, description="Kleur van het laatste beeld uit Overzij: gelijk aan comm_energy"
    )
