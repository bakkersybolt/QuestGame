"""tools/sim_scenarios.py: the scenarios of the simulator, the chunk store and the send window (sprint 6)."""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import sim_scenarios  # noqa: E402 - lives in tools/, found through the path above

from app.iot import contract  # noqa: E402
from app.services.quest_catalog import ONBOARDING_SERIES  # noqa: E402
from tests.factories import load_log_chunks  # noqa: E402
from tests.fixtures.log_chunks import make_fixtures  # noqa: E402
from tests.test_log_chunk_fixtures import derive_outings  # noqa: E402

FIRMWARE_CHUNK_BUFFER = 1536  # LOG_CHUNK_PAYLOAD_SIZE in firmware/lib/contract/src/messages.h

# Scenario -> the fixture of every step (None: a step of the series without a fixture)
FIXTURES = {
    "full": ["afternoon"],
    "partial": ["partial"],
    "go_to_place": ["go_to_place"],
    "no_time": ["no_time"],
    "first_contact_series": ["partial", "one_run", None, None, None],
}


def test_every_scenario_is_known():
    # The order of --help and the build plan: full|partial|first_contact_series|go_to_place|no_time
    assert list(sim_scenarios.SCENARIOS) == [
        "full",
        "partial",
        "first_contact_series",
        "go_to_place",
        "no_time",
    ]
    assert set(FIXTURES) == set(sim_scenarios.SCENARIOS)


@pytest.mark.parametrize("name", list(FIXTURES))
def test_a_scenario_sends_the_chunks_of_its_fixture(name):
    steps = sim_scenarios.steps(name)
    assert [step.fixture for step in steps] == FIXTURES[name]
    for step in steps:
        if step.fixture is not None:
            assert step.chunks(fixture_times=True) == load_log_chunks(step.fixture), step.name


def test_retimed_chunks_end_by_now_in_whole_minutes_with_a_new_session():
    step = sim_scenarios.steps("partial")[0]
    fixture = load_log_chunks("partial")
    now = 1_790_000_000
    chunks = step.chunks(now=now)
    assert re.fullmatch(r"[0-9a-f]{8}", chunks[0]["session_id"])
    assert chunks[0]["session_id"] != fixture[0]["session_id"]
    assert {c["session_id"] for c in chunks} == {chunks[0]["session_id"]}
    assert now - 60 < sim_scenarios.log_end(chunks) <= now
    shift = chunks[0]["boot_epoch"] - fixture[0]["boot_epoch"]
    assert shift % 60 == 0  # the clock minutes of the fixture stay, so the outings are cut the same way
    for got, want in zip(chunks, fixture, strict=True):
        assert got == {**want, "session_id": got["session_id"], "boot_epoch": want["boot_epoch"] + shift}
    # Every start gets its own session, so playing it again is not a duplicate for the backend
    assert step.chunks(now=now)[0]["session_id"] != chunks[0]["session_id"]


def test_a_session_without_time_stays_without_time():
    chunks = sim_scenarios.steps("no_time")[0].chunks(now=1_790_000_000)
    assert {c["boot_epoch"] for c in chunks} == {None}


@pytest.mark.parametrize("name", list(FIXTURES))
def test_every_chunk_is_valid_and_fits_the_firmware_buffer(name):
    for step in sim_scenarios.steps(name):
        for chunk in step.chunks():
            contract.LogChunk.model_validate(chunk)
            assert len(json.dumps(chunk, separators=(",", ":"))) < FIRMWARE_CHUNK_BUFFER


def test_first_contact_series_plays_klaar_als_step_1():
    """partial (2 of 3 runs) -> one_run (35%: first contact) -> the three quests of the series."""
    steps = sim_scenarios.steps("first_contact_series")
    assert [step.name for step in steps] == [
        "partial",
        "one_run",
        "series_be_outside",
        "series_stand_still",
        "series_run_intervals",
    ]
    assert steps[0].quest == make_fixtures.FIRST_QUEST
    assert steps[1].quest == make_fixtures.FOLLOW_UP_ONE_RUN
    for step, series in zip(steps[2:], ONBOARDING_SERIES, strict=True):
        assert step.quest == {
            "quest_type": str(series.quest_type),
            "params": dict(series.params),
            "energy_reward": series.energy_reward,
        }
    # Every step is a boot of its own
    assert len({step.chunks(fixture_times=True)[0]["session_id"] for step in steps}) == len(steps)


def _only_outing(step: sim_scenarios.Step) -> dict:
    (outing,) = derive_outings(step.chunks(fixture_times=True), make_fixtures.WEATHER)
    return outing


def test_the_series_steps_pass_their_quest():
    _, _, be_outside, stand_still, run_intervals = sim_scenarios.steps("first_contact_series")
    assert _only_outing(be_outside)["outdoor_minutes"] >= be_outside.quest["params"]["minutes"]
    assert _only_outing(stand_still)["longest_still_s"] >= stand_still.quest["params"]["seconds"]
    params = run_intervals.quest["params"]
    runs = _only_outing(run_intervals)["runs"]
    assert sum(1 for run in runs if run["duration_s"] >= params["seconds"] - 2) == params["runs"]
    # Not too much: be_outside and stand_still have no runs that could count elsewhere
    assert _only_outing(be_outside)["runs"] == [] and _only_outing(stand_still)["runs"] == []


def test_step_picks_one_step_and_rejects_unknown_ones():
    (step,) = sim_scenarios.steps("first_contact_series", 2)
    assert step.name == "one_run"
    with pytest.raises(ValueError, match="onbekend scenario"):
        sim_scenarios.steps("rennen")
    with pytest.raises(ValueError, match="stap 1 t/m 5"):
        sim_scenarios.steps("first_contact_series", 6)
    with pytest.raises(ValueError, match="stap 1 t/m 1"):
        sim_scenarios.steps("partial", 0)


@pytest.mark.parametrize(("speed", "seconds"), [(0, 30.0), (1, 30.0), (10, 3.0), (60, 1.0)])
def test_resend_time_out_scales_with_the_speed(speed, seconds):
    assert sim_scenarios.resend_after_for(speed) == seconds


def test_window_and_resend_follow_the_contract():
    assert sim_scenarios.WINDOW == contract.LOG_CHUNK_WINDOW
    assert sim_scenarios.RESEND_AFTER_S == contract.LOG_CHUNK_RESEND_AFTER_S


# --- The send window ---


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def sender_with(count: int) -> tuple[sim_scenarios.LogSender, Clock, list[dict]]:
    chunks = load_log_chunks("afternoon")[:count]
    clock = Clock()
    store = sim_scenarios.ChunkStore()
    store.add(chunks)
    return sim_scenarios.LogSender(store, clock=clock), clock, chunks


def seqs(due: list[tuple[dict, bool]]) -> list[tuple[int, bool]]:
    return [(chunk["seq"], again) for chunk, again in due]


def test_at_most_4_chunks_ahead_oldest_first():
    sender, _, chunks = sender_with(6)
    assert seqs(sender.due()) == [(0, False), (1, False), (2, False), (3, False)]
    assert sender.due() == []  # the window is full
    assert sender.ack(sim_scenarios.key(chunks[1]))
    assert seqs(sender.due()) == [(4, False)]
    assert sender.sent == 5 and sender.acked == 1


def test_a_chunk_without_ack_goes_again_after_30_s():
    sender, clock, chunks = sender_with(2)
    sender.due()
    clock.now = 29.9
    assert sender.due() == []
    sender.ack(sim_scenarios.key(chunks[0]))
    clock.now = 30.0
    assert seqs(sender.due()) == [(1, True)]  # its ack was lost
    clock.now = 59.9
    assert sender.due() == []  # the time-out starts again at the resend
    clock.now = 60.0
    assert seqs(sender.due()) == [(1, True)]
    assert sender.resent == 2
    assert sender.ack(sim_scenarios.key(chunks[1]))
    assert sender.idle and sender.due() == []


def test_a_duplicate_ack_changes_nothing():
    sender, _, chunks = sender_with(2)
    sender.due()
    assert sender.ack(sim_scenarios.key(chunks[0])) is True
    assert sender.ack(sim_scenarios.key(chunks[0])) is False
    assert sender.ack(("deadbeef", 7)) is False  # never had it
    assert sender.duplicate_acks == 2 and sender.acked == 1
    assert [c["seq"] for c in sender.store.pending] == [1]


def test_after_a_reconnect_everything_unacknowledged_goes_again():
    sender, _, _ = sender_with(5)
    sender.due()
    sender.reconnected()
    assert seqs(sender.due()) == [(0, False), (1, False), (2, False), (3, False)]


# --- The chunk store ---


def test_the_store_keeps_unacknowledged_chunks_in_a_file(tmp_path):
    path = tmp_path / "log.json"
    chunks = load_log_chunks("partial")[:3]
    store = sim_scenarios.ChunkStore.open(path)
    assert len(store) == 0 and not path.exists()
    store.add(chunks)
    store.add(chunks[:1])  # already there: not twice
    assert store.remove(sim_scenarios.key(chunks[1]))
    assert not store.remove(sim_scenarios.key(chunks[1]))

    again = sim_scenarios.ChunkStore.open(path)  # a next start
    assert again.pending == [chunks[0], chunks[2]]
    # The raw chunk is kept: wifi_rssi null stays null (it is not a left-out key)
    assert again.pending[0]["signals"][0]["wifi_rssi"] == chunks[0]["signals"][0]["wifi_rssi"]
    again.clear()
    assert not path.exists() and sim_scenarios.ChunkStore.open(path).pending == []


def test_chunk_text_is_like_watch_device():
    chunk = load_log_chunks("afternoon")[15]
    assert sim_scenarios.chunk_text(chunk) == "3f9a1c2e/15 (60 s, 22 r)"
