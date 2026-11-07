"""The quest catalog of sprint 6: the series after the first contact, the fixed messages and follow-ups."""

import pytest

from app.models.player import START_COMM_ENERGY
from app.services import quest_catalog as catalog
from app.services.quest_catalog import ONBOARDING_SERIES, QuestType


def test_series_params_fit_the_catalog():
    for step in ONBOARDING_SERIES:
        assert catalog.validate_params(step.quest_type, dict(step.params)) == dict(step.params)


def test_series_goes_from_the_first_contact_to_exactly_100():
    after_first_quest = START_COMM_ENERGY + catalog.ONBOARDING_QUEST_REWARD
    assert after_first_quest == catalog.FIRST_CONTACT_ENERGY == 35
    energies = [after_first_quest]
    for step in ONBOARDING_SERIES:
        energies.append(energies[-1] + step.energy_reward)
    assert energies == [35, 60, 75, 100]
    assert energies[-1] == catalog.MAX_COMM_ENERGY


def test_series_order_and_texts():
    assert [s.quest_type for s in ONBOARDING_SERIES] == [
        QuestType.BE_OUTSIDE,
        QuestType.STAND_STILL,
        QuestType.RUN_INTERVALS,
    ]
    assert ONBOARDING_SERIES[2].instruction == "Ren 4 keer kort, telkens 20 tellen."


def test_series_params_are_read_only():
    with pytest.raises(TypeError):
        ONBOARDING_SERIES[0].params["minutes"] = 1  # type: ignore[index] - checks the read-only mapping


def test_series_step_recognises_only_the_series():
    assert catalog.series_step("be_outside", {"minutes": 10}) == 1
    assert catalog.series_step("stand_still", {"seconds": 30}) == 2
    assert catalog.series_step("run_intervals", {"runs": 4, "seconds": 20}) == 3
    # The first onboarding quest comes before the series; a follow-up has other params
    assert catalog.series_step(catalog.ONBOARDING_QUEST_TYPE, catalog.ONBOARDING_QUEST_PARAMS) is None
    assert catalog.series_step("run_intervals", {"runs": 1, "seconds": 20}) is None


def test_fixed_messages():
    assert catalog.FIRST_CONTACT_TEMPLATE == "onboarding_first_contact"
    assert catalog.FULLY_CHARGED_TEMPLATE == "onboarding_fully_charged"
    assert catalog.FIRST_CONTACT_CLARITY == 45 and catalog.FULLY_CHARGED_CLARITY == 100
    assert catalog.FIRST_CONTACT_TEXT.startswith("Nieuwe wachter… ben jij daar?")
    assert catalog.first_contact_video_text("Wian") == "Beeldoproep van Wian… verbinding verbroken"
    assert "Ik ben Wian." in catalog.fully_charged_text("Wian")
    templates = {
        catalog.FIRST_CONTACT_TEMPLATE,
        catalog.FIRST_CONTACT_VIDEO_TEMPLATE,
        catalog.FULLY_CHARGED_TEMPLATE,
    }
    assert len(templates) == 3 and all(len(key) <= 64 for key in templates)  # messages.template_key


@pytest.mark.parametrize(
    ("quest_type", "params", "text"),
    [
        ("run_intervals", {"runs": 1, "seconds": 20}, "Nog 1 keer rennen! Ren nog 1 keer kort, 20 tellen."),
        (
            "run_intervals",
            {"runs": 2, "seconds": 20},
            "Nog 2 keer rennen! Ren nog 2 keer kort, telkens 20 tellen.",
        ),
        ("be_outside", {"minutes": 5}, "Nog 5 minuten buiten! Blijf nog 5 minuten buiten."),
    ],
)
def test_follow_up_instruction(quest_type, params, text):
    assert catalog.follow_up_instruction(quest_type, params) == text


@pytest.mark.parametrize("quest_type", ["stand_still", "go_to_place"])
def test_types_that_are_done_or_not_have_no_follow_up(quest_type):
    assert quest_type not in catalog.PARTIAL_QUEST_TYPES
    with pytest.raises(ValueError):
        catalog.follow_up_instruction(quest_type, {})
