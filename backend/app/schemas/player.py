"""The one player: reading and changing name and age (`/player`), logging in with a code, and test quests."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.iot.contract import DEVICE_ID_PATTERN
from app.models.guardian import GuardianElement
from app.schemas.device import UtcDatetime
from app.services.quest_catalog import (
    GO_TO_PLACE_RADIUS_M_DEFAULT,
    GO_TO_PLACE_RADIUS_M_MAX,
    GO_TO_PLACE_RADIUS_M_MIN,
)

LOGIN_CODE_PATTERN = r"^[0-9]{4}$"
LoginCode = Annotated[str, Field(pattern=LOGIN_CODE_PATTERN, description="Precies 4 cijfers")]
PLAYER_AGE_MIN = 6
PLAYER_AGE_MAX = 14


class PlayerLoginRequest(BaseModel):
    """POST /auth/player-login: the communicator (from the QR code, /c/<device_id>) and its code."""

    model_config = ConfigDict(extra="forbid")

    device_id: str = Field(pattern=DEVICE_ID_PATTERN)
    code: LoginCode


class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    age: int | None
    comm_energy: int = Field(ge=0, le=100, description="Communicatie-energie 0-100 (geheel getal)")
    buddy_element: GuardianElement | None = Field(description="Het maatje; null tot de eerste koppeling")
    onboarded_at: UtcDatetime | None = Field(description="Eerste koppeling; null = onboarding niet gedaan")


class PlayerUpdate(BaseModel):
    """PUT /player: replaces name and age (age may be null)."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    age: int | None = Field(default=None, ge=PLAYER_AGE_MIN, le=PLAYER_AGE_MAX)


class TestQuestCreate(BaseModel):
    """POST /player/test-quest: a go_to_place quest to a place, given by the admin on #9."""

    __test__ = False  # not a pytest test class, despite the name

    model_config = ConfigDict(extra="forbid")

    place_id: int
    radius_m: int = Field(
        default=GO_TO_PLACE_RADIUS_M_DEFAULT,
        ge=GO_TO_PLACE_RADIUS_M_MIN,
        le=GO_TO_PLACE_RADIUS_M_MAX,
        description="Aankomststraal in meters",
    )


class TestQuestRead(BaseModel):
    """The test quest that is now open for the player."""

    __test__ = False  # not a pytest test class, despite the name

    id: int
    place_id: int
    place_name: str
    radius_m: int
    instruction: str
