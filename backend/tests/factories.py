"""Shared test scenarios: a play area, places, sample answers of Overpass and Nominatim, and (sprint 5) the
player, communicators and an onboarded player, (sprint 5b) a linked player with a place and a test quest, and
(sprint 6) the sample log (tests/fixtures/log_chunks/), log sessions and outings.

Import from here, never from another test file. The samples keep the tests offline: Nominatim and Overpass are
always mocked (e.g. with `httpx.MockTransport`).
"""

import copy
import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device, DeviceMode
from app.models.game_event import GameEvent, GameEventKind
from app.models.game_settings import GameSettings
from app.models.guardian import Guardian, GuardianElement, GuardianStatus
from app.models.log import LogChunk, LogSession
from app.models.message import Message, MessageKind
from app.models.meter import WORKING_AT_START, Meter, MeterKey, MeterState
from app.models.outing import Outing, OutingResult, OutingStatus
from app.models.play_area import Place, PlayArea
from app.models.player import START_COMM_ENERGY, Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.models.yard_feature import YardFeature
from app.services.quest_catalog import (
    GO_TO_PLACE_RADIUS_M_DEFAULT,
    GO_TO_PLACE_REWARD,
    ONBOARDING_QUEST_INSTRUCTION,
    ONBOARDING_QUEST_PARAMS,
    ONBOARDING_QUEST_REWARD,
    ONBOARDING_QUEST_TYPE,
    QuestType,
    go_to_place_instruction,
)

# A square of about 200 x 200 m in the center of Utrecht, as a GeoJSON Polygon ([lon, lat], closed ring)
SQUARE_UTRECHT: dict[str, Any] = {
    "type": "Polygon",
    "coordinates": [
        [
            [5.1200, 52.0898],
            [5.1229, 52.0898],
            [5.1229, 52.0916],
            [5.1200, 52.0916],
            [5.1200, 52.0898],
        ]
    ],
}
SQUARE_CENTER = {"lat": 52.0907, "lon": 5.12145}

# Points as `{"lat", "lon"}`, so a test can send `json={"name": ..., **POINT_INSIDE}`
POINT_INSIDE = {"lat": 52.0905, "lon": 5.1210}
POINT_OUTSIDE = {"lat": 52.1000, "lon": 5.1300}

UNSET: Any = object()


def square() -> dict[str, Any]:
    """A fresh copy of SQUARE_UTRECHT, safe to change in a test."""
    return copy.deepcopy(SQUARE_UTRECHT)


async def make_play_area(
    db: AsyncSession, boundary: dict[str, Any] | None = UNSET, name: str = "Speelveld"
) -> PlayArea:
    """The play area; with SQUARE_UTRECHT by default, `boundary=None` for "no boundary drawn yet"."""
    if boundary is UNSET:
        boundary = square()
    center = SQUARE_CENTER if boundary is not None else {"lat": 52.1326, "lon": 5.2913}
    play_area = PlayArea(name=name, boundary=boundary, center_lat=center["lat"], center_lon=center["lon"])
    db.add(play_area)
    await db.commit()
    await db.refresh(play_area)
    return play_area


async def make_yard_feature(db: AsyncSession, play_area: PlayArea, **overrides: Any) -> YardFeature:
    """A tree inside SQUARE_UTRECHT; override any field (`kind="path", geometry={...}`, ...)."""
    fields: dict[str, Any] = {
        "kind": "tree",
        "geometry": {"type": "Point", "coordinates": [POINT_INSIDE["lon"], POINT_INSIDE["lat"]]},
        "label": None,
        "crown_radius_m": 2.5,
        "needs_check": False,
        "source": "user",
        **overrides,
    }
    feature = YardFeature(play_area_id=play_area.id, **fields)
    db.add(feature)
    await db.commit()
    await db.refresh(feature)
    return feature


async def make_place(db: AsyncSession, play_area: PlayArea, **overrides: Any) -> Place:
    """An own place inside SQUARE_UTRECHT; override any field (`source="osm", osm_id="node/1"`, ...)."""
    fields: dict[str, Any] = {
        "name": "De grote eik",
        "kind": "custom",
        "source": "custom",
        "osm_id": None,
        "enabled": True,
        **POINT_INSIDE,
        **overrides,
    }
    place = Place(play_area_id=play_area.id, **fields)
    db.add(place)
    await db.commit()
    await db.refresh(place)
    return place


# Nominatim answer (`/search?format=jsonv2`): lat and lon are strings, as Nominatim sends them
NOMINATIM_SAMPLE: list[dict[str, Any]] = [
    {
        "place_id": 1,
        "lat": "52.0907374",
        "lon": "5.1214209",
        "category": "place",
        "type": "square",
        "display_name": "Domplein, Binnenstad, Utrecht, Nederland",
    },
    {
        "place_id": 2,
        "lat": "52.0894",
        "lon": "5.1100",
        "category": "highway",
        "type": "residential",
        "display_name": "Lange Smeestraat, Utrecht, Nederland",
    },
]


# --- Meenscharweg 39 (fixtures from the brainstorm, tests/fixtures/playfield/) ---------------------------

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "playfield"

# The base (address point) of Meenscharweg 39, as in expected_playfield.json
MEENSCHARWEG_BASE = (52.98491268, 5.86354759)
MEENSCHARWEG_ADDRESS = "Meenscharweg 39, 8467SC Vegelinsoord"

# The rectangle around the base in meters (west, east, south, north). It holds the whole yard of erf.geojson
# (x -41.7..45.7, y -26.1..44.6) and all 10 targets of expected_playfield.json, also the ditch 32.5 m south
# and the gate 41.7 m north. So it is about 100 x 88 m, larger than the 70 x 70 m of the build plan.
MEENSCHARWEG_RECT_M = (-48.0, 52.0, -38.0, 50.0)


def _offset(base: tuple[float, float], east_m: float, north_m: float) -> list[float]:
    """`[lon, lat]` at `east_m`/`north_m` from `base` (same constants as make_map.py `Proj`)."""
    lat0, lon0 = base
    kx = 111320.0 * math.cos(math.radians(lat0))
    return [lon0 + east_m / kx, lat0 + north_m / 110540.0]


def meenscharweg_polygon() -> dict[str, Any]:
    """The play boundary for the golden tests: a GeoJSON Polygon (closed ring, counterclockwise)."""
    west, east, south, north = MEENSCHARWEG_RECT_M
    corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    return {"type": "Polygon", "coordinates": [[_offset(MEENSCHARWEG_BASE, x, y) for x, y in corners]]}


@cache
def _read_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


def load_fixture(name: str) -> Any:
    """A fresh copy of a JSON fixture from tests/fixtures/playfield/ (e.g. "osm_raw.json")."""
    return json.loads(_read_fixture(name))


# Overpass answer (`out geom`) around Meenscharweg 39
OVERPASS_MEENSCHARWEG: dict[str, Any] = load_fixture("osm_raw.json")

# PDOK Locatieserver answer (`/free?fq=type:adres`) for "Meenscharweg 39"
PDOK_SAMPLE: dict[str, Any] = load_fixture("pdok_locatieserver.json")

# erf.geojson `poi_type` (Dutch, prototype) -> PlaceKind
ERF_POI_KINDS = {
    "boom": "tree",
    "gras": "lawn",
    "schuur": "shed",
    "erf": "yard",
    "poort": "gate",
    "pad": "path",
}


def yard_features_from_fixture() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """erf.geojson as plain fields: `(yard features, own targets)`, ready for `YardFeature(**f)` and
    `Place(**p)` (without `play_area_id`). Plain dicts, so pure tests need no database.

    - `kind` = YardKind; `r` -> `crown_radius_m`; `check` -> `needs_check`; `source` = "user".
    - `kind: poi` -> an own target (`source` = "custom") with the kind from ERF_POI_KINDS and `label` as name.
    """
    features: list[dict[str, Any]] = []
    places: list[dict[str, Any]] = []
    for item in load_fixture("erf.geojson")["features"]:
        props, geometry = item["properties"], item["geometry"]
        if props["kind"] == "poi":
            lon, lat = geometry["coordinates"]
            places.append(
                {
                    "name": props["label"],
                    "kind": ERF_POI_KINDS[props["poi_type"]],
                    "lat": lat,
                    "lon": lon,
                    "source": "custom",
                    "osm_id": None,
                    "enabled": True,
                }
            )
            continue
        features.append(
            {
                "kind": props["kind"],
                "geometry": geometry,
                "label": props.get("label"),
                "crown_radius_m": float(props["r"]) if "r" in props else None,
                "needs_check": bool(props.get("check", False)),
                "source": "user",
            }
        )
    return features, places


async def make_meenscharweg(db: AsyncSession, with_yard: bool = True) -> PlayArea:
    """The play area of Meenscharweg 39: polygon, base and address; with the yard and own targets of
    erf.geojson unless `with_yard=False`. No OSM targets (those come from a map refresh)."""
    lat, lon = MEENSCHARWEG_BASE
    play_area = PlayArea(
        name="Speelveld",
        boundary=meenscharweg_polygon(),
        center_lat=lat,
        center_lon=lon,
        address=MEENSCHARWEG_ADDRESS,
        base_lat=lat,
        base_lon=lon,
        radius_m=50,
        warning_margin_m=10,
    )
    db.add(play_area)
    await db.flush()
    if with_yard:
        features, places = yard_features_from_fixture()
        db.add_all(YardFeature(play_area_id=play_area.id, **f) for f in features)
        db.add_all(Place(play_area_id=play_area.id, **p) for p in places)
    await db.commit()
    await db.refresh(play_area)
    return play_area


# --- Device messages (contract/messages.json) -----------------------------------------------------------


def info_payload(**overrides: Any) -> bytes:
    """An `info` message as the FireBeetle sends it (with `ip` and `reset_reason`), ready for
    `handle_device_message(..., topic("<id>", KIND_INFO), payload)`. Leave a field out with `ip=UNSET`."""
    fields: dict[str, Any] = {
        "v": 1,
        "firmware": "0.1.0",
        "board": "firebeetle2-esp32s3",
        "ip": "192.168.1.42",
        "reset_reason": "power_on",
        **overrides,
    }
    return json.dumps({k: v for k, v in fields.items() if v is not UNSET}).encode()


def components_payload(**components: Any) -> bytes:
    """A `components` message (retained topic `components`); without arguments the test set of 2026-11-03:
    everything works except the camera, and there is no SD card."""
    if not components:
        components = {
            "imu": {"state": "ok", "detail": "LSM6DS3TR-C"},
            "camera": {"state": "missing", "detail": "geen antwoord op 0x30 (flex-kabel?)"},
            "storage": {"state": "missing", "detail": "geen kaart (of breakout niet gevonden)"},
            "speaker": {"state": "unchecked"},
        }
    return json.dumps({"v": 1, "components": components}).encode()


def live_payload(**overrides: Any) -> bytes:
    """A `live` message (topic `live`, never stored) with the measurements of the live stream."""
    fields: dict[str, Any] = {
        "v": 1,
        "uptime_ms": 12_000,
        "data": {"heap": 251_234, "psram_free": 8_123_456, "rssi": -61, "chip_temp_c": 40.5},
        **overrides,
    }
    return json.dumps(fields).encode()


# --- Onboarding (sprint 5): player, communicator, linked state ---------------------------------------------

# The texts of the first message of the communicator itself (Besluiten, "Koppelen", sprint 5 build plan)
ENERGY_LOW_TEXT = "Communicatie-energie laag! Laad op door buiten te rennen."
ENERGY_LOW_TEMPLATE = "onboarding_energy_low"
LINKED_AT = datetime(2026, 11, 7, 15, 0, tzinfo=UTC)


async def make_player(db: AsyncSession, **overrides: Any) -> Player:
    """The player as `ensure_player` makes it (name "Speler", energy 5, not onboarded); override any field."""
    player = Player(**{"name": "Speler", "comm_energy": START_COMM_ENERGY, **overrides})
    db.add(player)
    await db.commit()
    await db.refresh(player)
    return player


async def make_device(db: AsyncSession, device_id: str = "comm-1", **overrides: Any) -> Device:
    """A communicator without code, not linked (`mode` unlinked); e.g. `login_code="3751"`, `online=True`."""
    fields: dict[str, Any] = {
        "name": "Communicator",
        "online": False,
        "mode": DeviceMode.UNLINKED,
        **overrides,
    }
    device = Device(device_id=device_id, **fields)
    db.add(device)
    await db.commit()
    await db.refresh(device)
    return device


async def make_linked_player(
    db: AsyncSession,
    player: Player | None = None,
    device: Device | None = None,
    buddy: GuardianElement = GuardianElement.WIND,
) -> tuple[Player, Device]:
    """The state right after the first player login (stroom D, step 3), written directly (independent of
    `link_device`): four offline guardians, nine meters (battery, movement and connection working), the open
    first quest, the message "Communicatie-energie laag!" and the communicator (code 3751) on low_energy."""
    player = player or await make_player(db)
    device = device or await make_device(db, login_code="3751", online=True, last_seen_at=LINKED_AT)
    player.onboarded_at = LINKED_AT
    player.buddy_element = buddy
    player.comm_energy = START_COMM_ENERGY
    device.player_id = player.id
    device.mode = DeviceMode.LOW_ENERGY
    db.add_all(
        Guardian(player_id=player.id, element=element, status=GuardianStatus.OFFLINE)
        for element in GuardianElement
    )
    db.add_all(
        Meter(
            player_id=player.id,
            key=key,
            state=MeterState.WORKING if key in WORKING_AT_START else MeterState.NEEDS_REPAIR,
        )
        for key in MeterKey
    )
    db.add(
        Quest(
            player_id=player.id,
            source=QuestSource.ONBOARDING,
            quest_type=ONBOARDING_QUEST_TYPE,
            params=dict(ONBOARDING_QUEST_PARAMS),
            instruction=ONBOARDING_QUEST_INSTRUCTION,
            energy_reward=ONBOARDING_QUEST_REWARD,
            status=QuestStatus.OPEN,
        )
    )
    db.add(
        Message(
            player_id=player.id,
            guardian_element=None,
            kind=MessageKind.TEXT,
            template_key=ENERGY_LOW_TEMPLATE,
            text=ENERGY_LOW_TEXT,
            clarity=100,
        )
    )
    await db.commit()
    await db.refresh(player)
    await db.refresh(device)
    return player, device


# --- Compass (sprint 5b): a linked player with a place, and a test quest to it ----------------------------

# The place of the scenario (inside SQUARE_UTRECHT) and its compass target in micro-degrees
SHED = {"name": "Schuur", "kind": "shed", "lat": 52.0905, "lon": 5.121}
SHED_LAT_E6 = 52_090_500
SHED_LON_E6 = 5_121_000


async def make_linked_player_with_place(db: AsyncSession) -> tuple[Player, Device, Place]:
    """A linked player (`make_linked_player`: open onboarding quest, comm-1 on low_energy, compass_mode quest)
    and a play area with one place, "Schuur" (no quest to it yet: see `make_go_to_place_quest`)."""
    player, device = await make_linked_player(db)
    play_area = await make_play_area(db)
    place = await make_place(db, play_area, **SHED)
    return player, device, place


async def make_go_to_place_quest(
    db: AsyncSession,
    player: Player,
    place: Place,
    radius_m: int = GO_TO_PLACE_RADIUS_M_DEFAULT,
    source: QuestSource = QuestSource.TEST,
) -> Quest:
    """An open go_to_place quest to `place`, as POST /player/test-quest leaves it: an open quest of the player
    becomes `cancelled` first (at most one is open). Written directly, independent of the endpoint."""
    for open_quest in await db.scalars(
        select(Quest).where(Quest.player_id == player.id, Quest.status == QuestStatus.OPEN)
    ):
        open_quest.status = QuestStatus.CANCELLED
    quest = Quest(
        player_id=player.id,
        source=source,
        quest_type=QuestType.GO_TO_PLACE,
        params={"place_id": place.id, "radius_m": radius_m},
        place_id=place.id,
        instruction=go_to_place_instruction(place.name),
        energy_reward=GO_TO_PLACE_REWARD,
        status=QuestStatus.OPEN,
    )
    db.add(quest)
    await db.commit()
    await db.refresh(quest)
    return quest


# --- The continuous log and outings (sprint 6) ------------------------------------------------------------

# The sample log: <scenario>.json (log_chunk payloads) and expected.json, written by make_fixtures.py there
LOG_CHUNK_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "log_chunks"


@cache
def _read_log_fixture(name: str) -> str:
    return (LOG_CHUNK_FIXTURES / name).read_text(encoding="utf-8")


def load_log_chunks(scenario: str) -> list[dict[str, Any]]:
    """A fresh copy of the chunks of a scenario: afternoon, partial, one_run, go_to_place or no_time."""
    return json.loads(_read_log_fixture(f"{scenario}.json"))


def load_expected_outings() -> dict[str, Any]:
    """A fresh copy of expected.json: per scenario the outings the backend must derive (see its `_rules`)."""
    return json.loads(_read_log_fixture("expected.json"))


def log_chunk_payload(**overrides: Any) -> bytes:
    """A `log_chunk` message: the first chunk of the afternoon (10 indoor minutes follow), ready for
    `handle_device_message(..., topic("<id>", KIND_LOG_CHUNK), payload)`. Override any field
    (`seq=3`, `boot_epoch=None`); leave one out with `UNSET`."""
    fields = {**load_log_chunks("afternoon")[0], **overrides}
    return json.dumps({k: v for k, v in fields.items() if v is not UNSET}).encode()


async def make_log_session(
    db: AsyncSession, device: Device, session_id: str = "3f9a1c2e", **overrides: Any
) -> LogSession:
    """A log session of `device` as the afternoon fixture starts it (boot 2026-11-07 13:59:56 UTC, first
    line at 14:00:00); `boot_epoch=None, started_at=None, last_line_at=None` for one without clock time."""
    expected = load_expected_outings()["afternoon"]
    started_at = datetime(2026, 11, 7, 14, 0, tzinfo=UTC)
    fields: dict[str, Any] = {
        "boot_epoch": expected["boot_epoch"],
        "started_at": started_at,
        "last_line_at": started_at + timedelta(seconds=expected["seconds"] - 1),
        **overrides,
    }
    session = LogSession(device_pk=device.id, session_id=session_id, **fields)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def make_outing(
    db: AsyncSession,
    device: Device,
    *,
    quest: Quest | None = None,
    log_session: LogSession | None = None,
    status: OutingStatus = OutingStatus.EVALUATED,
    result: dict[str, Any] | None | Any = UNSET,
    **overrides: Any,
) -> Outing:
    """An outing of `device` like the afternoon fixture (14:10-14:22 UTC). With status `evaluated` it gets
    the result of the afternoon (3 runs of 22 s, run_intervals 3/3, +30) unless `result` is given: a dict
    overrides fields of that result, `result=None` leaves it out. `receiving` has no `ended_at` and no
    result by default."""
    expected = load_expected_outings()["afternoon"]["outings"][0]
    receiving = status == OutingStatus.RECEIVING
    fields: dict[str, Any] = {
        "started_at": datetime.fromisoformat(expected["started_at"]),
        "ended_at": None if receiving else datetime.fromisoformat(expected["ended_at"]),
        **overrides,
    }
    outing = Outing(
        device_pk=device.id,
        quest_id=quest.id if quest is not None else None,
        log_session_id=log_session.id if log_session is not None else None,
        status=status,
        **fields,
    )
    db.add(outing)
    await db.flush()
    if result is UNSET:
        result = {} if status == OutingStatus.EVALUATED else None
    if result is not None:
        with_quest = quest is not None
        db.add(
            OutingResult(
                outing_id=outing.id,
                **{
                    "outdoor_seconds": expected["outdoor_seconds"],
                    "steps": expected["steps"],
                    "runs": expected["runs"],
                    "passed": expected["passed"] if with_quest else None,
                    "energy_gained": expected["energy_gained"] if with_quest else 0,
                    "fraction": expected["fraction"] if with_quest else None,
                    "details": (
                        [{"requirement": "runs", "asked": 3, "measured": expected["valid_runs"], "met": True}]
                        if with_quest
                        else []
                    ),
                    "timeline": [
                        {"minute": m, "activity": {"s": 5, "w": 55, "r": 0}, "outdoor_score": 1.0}
                        for m in range(expected["outdoor_minutes"])
                    ],
                    "weather_used": True,
                    **result,
                },
            )
        )
    await db.commit()
    await db.refresh(outing)
    return outing


# --- #12 Metingen (sprint 6b): game settings and an afternoon with an outing ------------------------------


async def make_game_settings(
    db: AsyncSession,
    values: dict[str, Any],
    version: int = 1,
    *,
    is_active: bool = True,
    note: str | None = None,
) -> GameSettings:
    """A stored version of the game settings (`values` may leave keys out: they get the default). An active
    one makes the other versions inactive, so exactly one is active."""
    if is_active:
        for other in await db.scalars(select(GameSettings).where(GameSettings.is_active.is_(True))):
            other.is_active = False
    row = GameSettings(version=version, values=values, note=note, is_active=is_active)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@dataclass
class Afternoon:
    """`make_afternoon_with_outing`: what a test of #12 needs."""

    player: Player
    device: Device
    log_session: LogSession
    outing: Outing
    quest: Quest
    next_quest: Quest
    receiving: Outing | None


async def make_afternoon_with_outing(db: AsyncSession, *, with_receiving: bool = False) -> Afternoon:
    """The scenario "middag met rondje": a linked player, the 28 log chunks of the afternoon fixture stored,
    the outing 14:10-14:22 evaluated (run_intervals 3/3, +30 to 35%), the first quest completed, the first
    series step open and the game events of all that (link at 13:55, evaluation at 14:30). With
    `with_receiving` a second outing (14:40, no chunks) that is still `receiving`. Written directly,
    independent of the log sync and the evaluation."""
    player, device = await make_linked_player(db)
    log_session = await make_log_session(db, device)
    received_at = datetime(2026, 11, 7, 14, 30, tzinfo=UTC)
    linked_at = datetime(2026, 11, 7, 13, 55, tzinfo=UTC)
    db.add_all(
        LogChunk(
            log_session_id=log_session.id,
            seq=chunk["seq"],
            start_ms=chunk["start_ms"],
            payload=chunk,
            received_at=received_at,
        )
        for chunk in load_log_chunks("afternoon")
    )
    quest = await db.scalar(select(Quest).where(Quest.player_id == player.id))
    assert quest is not None
    outing = await make_outing(db, device, quest=quest, log_session=log_session)
    quest.status = QuestStatus.COMPLETED
    player.comm_energy = START_COMM_ENERGY + ONBOARDING_QUEST_REWARD
    next_quest = Quest(
        player_id=player.id,
        source=QuestSource.ONBOARDING,
        quest_type=QuestType.BE_OUTSIDE,
        params={"minutes": 10},
        instruction="Blijf 10 minuten buiten. Je communicator vangt dan meer signaal op.",
        energy_reward=25,
        status=QuestStatus.OPEN,
    )
    db.add(next_quest)
    await db.flush()
    message = await db.scalar(select(Message).where(Message.player_id == player.id))
    assert message is not None
    events = [
        (linked_at, GameEventKind.ENERGY_CHANGED, {"energy_after": START_COMM_ENERGY}),
        (linked_at, GameEventKind.QUEST_OPENED, {"quest_id": quest.id}),
        (linked_at, GameEventKind.MESSAGE_RECEIVED, {"message_id": message.id}),
        (
            LINKED_AT,
            GameEventKind.MODE_CHANGED,
            {"detail": {"mode": "low_energy", "device_id": device.device_id}},
        ),
        (
            received_at,
            GameEventKind.ENERGY_CHANGED,
            {
                "energy_before": START_COMM_ENERGY,
                "energy_after": player.comm_energy,
                "quest_id": quest.id,
                "outing_id": outing.id,
            },
        ),
        (received_at, GameEventKind.QUEST_COMPLETED, {"quest_id": quest.id, "outing_id": outing.id}),
        (received_at, GameEventKind.QUEST_OPENED, {"quest_id": next_quest.id, "outing_id": outing.id}),
    ]
    db.add_all(
        GameEvent(player_id=player.id, occurred_at=at, kind=kind, **fields) for at, kind, fields in events
    )
    receiving = None
    if with_receiving:
        receiving = await make_outing(
            db,
            device,
            quest=next_quest,
            log_session=log_session,
            status=OutingStatus.RECEIVING,
            started_at=datetime(2026, 11, 7, 14, 40, tzinfo=UTC),
        )
    await db.commit()
    for row in (player, quest, next_quest, outing):
        await db.refresh(row)
    return Afternoon(player, device, log_session, outing, quest, next_quest, receiving)
