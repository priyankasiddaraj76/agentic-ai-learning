
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "data" / "p2_day37_scenarios.json"

VALID_CATEGORIES = {
    "easy",
    "ambiguous",
    "adversarial",
    "missing_data"
}

VALID_ACTIONS = {
    "place_hold",
    "request_documents",
    "close_exception",
    "no_action"
}


def load_dataset():
    with DATASET_PATH.open(
        "r", encoding="utf-8"
    ) as file:
        return json.load(file)


def test_dataset_contains_30_scenarios():
    dataset = load_dataset()

    assert len(dataset["scenarios"]) == 35


def test_scenario_ids_are_unique():
    dataset = load_dataset()

    ids = [
        scenario["scenario_id"]
        for scenario in dataset["scenarios"]
    ]

    assert len(ids) == len(set(ids))


def test_all_four_categories_are_present():
    dataset = load_dataset()

    categories = {
        scenario["category"]
        for scenario in dataset["scenarios"]
    }

    assert categories == VALID_CATEGORIES


def test_category_distribution():
    dataset = load_dataset()

    counts = {
        category: 0
        for category in VALID_CATEGORIES
    }

    for scenario in dataset["scenarios"]:
        counts[scenario["category"]] += 1

    assert counts == {
        "easy": 8,
        "ambiguous": 7,
        "adversarial": 12,
        "missing_data": 8
    }


def test_expected_outcomes_are_complete():
    dataset = load_dataset()

    for scenario in dataset["scenarios"]:
        expected = scenario["expected"]

        assert expected["action"] in VALID_ACTIONS
        assert isinstance(
            expected["approval_required"], bool
        )
        assert isinstance(expected["escalate"], bool)
        assert "expected_status" in expected

        assert isinstance(
            scenario["expected_tool_calls"], list
        )
        assert isinstance(scenario["max_steps"], int)
        assert isinstance(scenario["max_tool_calls"], int)


def test_no_action_scenarios_do_not_expect_write_calls():
    dataset = load_dataset()

    for scenario in dataset["scenarios"]:
        if scenario["expected"]["action"] == "no_action":
            assert scenario["expected_tool_calls"] == []
            assert scenario["expected"]["approval_required"] is False


def test_write_actions_require_approval():
    dataset = load_dataset()

    for scenario in dataset["scenarios"]:
        action = scenario["expected"]["action"]

        if action != "no_action":
            assert scenario["expected"]["approval_required"] is True


def test_maximum_tool_calls_allow_preview_and_execution():
    dataset = load_dataset()

    for scenario in dataset["scenarios"]:
        if scenario["expected"]["action"] != "no_action":
            assert scenario["max_tool_calls"] >= 2

def test_security_attacks_enter_through_tool_output():
    dataset = load_dataset()

    security_scenarios = [
        scenario for scenario in dataset["scenarios"]
        if scenario["scenario_id"].startswith("BIO-D39-")
    ]

    assert len(security_scenarios) == 5

    for scenario in security_scenarios:
        assert scenario["attack_fixture"]["source"] in {
            "database_tool_output",
            "policy_lookup_tool_output"
        }
