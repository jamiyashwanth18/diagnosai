"""Unit tests for the generic condition-pack loader (app/conditions/loader.py)."""

import json

import pytest

from app.conditions.loader import ConditionPackConfigError, evaluate_criteria, load_condition_pack
from app.conditions.packs.axspa import PACK as AXSPA_PACK


def _write_config(tmp_path, name, config):
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps(config))
    return path


_VALID_SECOND_CONDITION_CONFIG = {
    "name": "demo-condition",
    "criteria": [
        {"name": "Elevated marker X", "weight": 0.6},
        {"name": "Symptom Y reported", "weight": 0.4},
    ],
    "signals": {
        "marker_x_elevated": {"input": "marker_x", "type": "boolean"},
        "symptom_y_positive": {"input": "symptom_y", "type": "positive_answer"},
    },
    "rules": {
        "Elevated marker X": ["marker_x_elevated"],
        "Symptom Y reported": ["symptom_y_positive"],
    },
    "thresholds": {"high": 0.5, "moderate": 0.25},
    "scoring": {"min_criteria_met_to_score": 1},
}


def test_ac048_axspa_pack_loads_its_rules_signals_and_criteria_from_configuration() -> None:
    assert AXSPA_PACK.name == "axSpA"
    assert "Inflammatory back pain" in AXSPA_PACK.criteria
    assert "stiffness_positive" in AXSPA_PACK.signals
    assert AXSPA_PACK.rules["Positive NSAID response"] == ["nsaid_response_positive"]


def test_ac048_axspa_pack_evaluates_criteria_from_its_own_rules() -> None:
    criteria_met = evaluate_criteria(
        AXSPA_PACK,
        {
            "stiffness": "Yes, worse after rest",
            "night_pain": "No",
            "nsaid_response": "No",
            "family_history": "No",
            "body_map": "No region selected",
            "has_sacroiliitis_evidence": False,
            "has_elevated_crp": False,
        },
    )

    assert criteria_met["Inflammatory back pain"] is True
    assert criteria_met["Positive NSAID response"] is False
    assert set(criteria_met) == set(AXSPA_PACK.criteria)


def test_ac048_malformed_axspa_pack_missing_criteria_section_fails_clearly(tmp_path) -> None:
    broken = {"signals": AXSPA_PACK.signals, "rules": AXSPA_PACK.rules}
    path = _write_config(tmp_path, "axspa-pack-broken", broken)

    with pytest.raises(ConditionPackConfigError, match="criteria"):
        load_condition_pack(path)


def test_ac049_a_new_condition_pack_loads_from_configuration_alone(tmp_path) -> None:
    path = _write_config(tmp_path, "demo-condition", _VALID_SECOND_CONDITION_CONFIG)

    pack = load_condition_pack(path)

    assert pack.name == "demo-condition"
    assert pack.criteria == ("Elevated marker X", "Symptom Y reported")
    criteria_met = evaluate_criteria(pack, {"marker_x": True, "symptom_y": "Yes, present"})
    assert criteria_met == {
        "Elevated marker X": True,
        "Symptom Y reported": True,
    }


def test_ac049_new_condition_pack_missing_signals_section_fails_clearly(tmp_path) -> None:
    broken = dict(_VALID_SECOND_CONDITION_CONFIG)
    broken.pop("signals")
    path = _write_config(tmp_path, "demo-condition-broken", broken)

    with pytest.raises(ConditionPackConfigError, match="signals"):
        load_condition_pack(path)


def test_ac049_new_condition_pack_with_unknown_signal_in_a_rule_fails_clearly(tmp_path) -> None:
    broken = {
        **_VALID_SECOND_CONDITION_CONFIG,
        "rules": {
            **_VALID_SECOND_CONDITION_CONFIG["rules"],
            "Elevated marker X": ["no_such_signal"],
        },
    }
    path = _write_config(tmp_path, "demo-condition-unknown-signal", broken)

    with pytest.raises(ConditionPackConfigError, match="unknown signal"):
        load_condition_pack(path)


def test_rejects_a_configuration_file_that_is_not_valid_json(tmp_path) -> None:
    path = tmp_path / "not-json.json"
    path.write_text("{not valid json")

    with pytest.raises(ConditionPackConfigError):
        load_condition_pack(path)
