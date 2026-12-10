"""Generic condition-pack loader (US-020): reads a condition's detection signals,
criteria and rules from its JSON configuration, and evaluates that configuration
against a patient's inputs. Nothing here names a specific condition: adding a second
condition is supplying a new configuration file, not changing this module (AC-049).

A configuration is a JSON object with three required sections:
- "criteria": an ordered list of {"name": str, "weight": float} entries - the
  condition's criteria, in the fixed order they are always reported.
- "signals": a mapping of signal name to {"input": str, "type": str} - how to read
  one boolean signal from the patient inputs the caller supplies.
- "rules": a mapping of each criterion name to the list of signal names that satisfy
  it (a criterion is met when any one of its signals is true).

An optional "thresholds" section ({"high": float, "moderate": float}) and "scoring"
section ({"min_criteria_met_to_score": int}) tune how criteria met combine into a
tier; both default when absent.

A configuration missing a required section, or malformed inside one, fails loading
with a ConditionPackConfigError naming the pack and the problem, rather than loading
partially or silently falling back to other logic (AC-048, AC-049).
"""

import json
from dataclasses import dataclass
from pathlib import Path

_REQUIRED_SECTIONS = ("criteria", "signals", "rules")

# The signal evaluators every condition pack can use; condition-specific meaning
# lives only in which input each signal reads and the fixed way this list says to
# read it, never in this module.
_SIGNAL_TYPES = ("positive_answer", "has_region", "boolean")


class ConditionPackConfigError(ValueError):
    """Raised when a condition pack's configuration is invalid or incomplete."""


@dataclass(frozen=True)
class ConditionPack:
    """A condition's detection logic, loaded from its configuration file."""

    name: str
    criteria: tuple[str, ...]
    weights: dict[str, float]
    signals: dict[str, dict[str, str]]
    rules: dict[str, list[str]]
    high_threshold: float
    moderate_threshold: float
    min_criteria_met_to_score: int


def load_condition_pack(path: Path | str) -> ConditionPack:
    """Load and validate one condition pack configuration file.

    Raises ConditionPackConfigError, naming the pack and the missing or invalid
    section, rather than returning a partially usable pack (AC-048, AC-049).
    """
    path = Path(path)
    name = path.stem
    try:
        with path.open() as config_file:
            config = json.load(config_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration could not be read: {exc}"
        ) from exc

    if not isinstance(config, dict):
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration is invalid: it must be a JSON object."
        )
    name = config.get("name") or name

    missing = [section for section in _REQUIRED_SECTIONS if section not in config]
    if missing:
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration is invalid or incomplete: "
            f"missing required section(s): {', '.join(missing)}."
        )

    criteria_config = config["criteria"]
    if not isinstance(criteria_config, list) or not criteria_config:
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration is invalid: its criteria section "
            "must list at least one criterion."
        )
    signals_config = config["signals"]
    if not isinstance(signals_config, dict) or not signals_config:
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration is invalid or incomplete: its "
            "signals section must define at least one signal."
        )
    rules_config = config["rules"]
    if not isinstance(rules_config, dict) or not rules_config:
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration is invalid or incomplete: its "
            "rules section must map each criterion to the signals that satisfy it."
        )

    try:
        criteria_names = tuple(item["name"] for item in criteria_config)
        weights = {item["name"]: float(item.get("weight", 0.0)) for item in criteria_config}
    except (KeyError, TypeError) as exc:
        raise ConditionPackConfigError(
            f"The {name} condition pack configuration is invalid: each criteria entry "
            "needs a 'name'."
        ) from exc

    for signal_name, signal_config in signals_config.items():
        if not isinstance(signal_config, dict) or "input" not in signal_config:
            raise ConditionPackConfigError(
                f"The {name} condition pack configuration is invalid: signal "
                f"'{signal_name}' needs an 'input'."
            )
        if signal_config.get("type") not in _SIGNAL_TYPES:
            raise ConditionPackConfigError(
                f"The {name} condition pack configuration is invalid: signal "
                f"'{signal_name}' has an unknown type."
            )

    rules: dict[str, list[str]] = {}
    for criterion in criteria_names:
        if criterion not in rules_config:
            raise ConditionPackConfigError(
                f"The {name} condition pack configuration is invalid: no rule maps to "
                f"criterion '{criterion}'."
            )
        criterion_signals = rules_config[criterion]
        unknown = [s for s in criterion_signals if s not in signals_config]
        if unknown:
            raise ConditionPackConfigError(
                f"The {name} condition pack configuration is invalid: criterion "
                f"'{criterion}' refers to unknown signal(s): {', '.join(unknown)}."
            )
        rules[criterion] = list(criterion_signals)

    thresholds = config.get("thresholds", {})
    scoring_config = config.get("scoring", {})
    return ConditionPack(
        name=name,
        criteria=criteria_names,
        weights=weights,
        signals=signals_config,
        rules=rules,
        high_threshold=float(thresholds.get("high", 0.66)),
        moderate_threshold=float(thresholds.get("moderate", 0.33)),
        min_criteria_met_to_score=int(scoring_config.get("min_criteria_met_to_score", 1)),
    )


def _evaluate_signal(signal_config: dict[str, str], inputs: dict[str, object]) -> bool:
    value = inputs.get(signal_config["input"])
    signal_type = signal_config["type"]
    if signal_type == "positive_answer":
        return bool(value) and str(value).strip().lower().startswith("yes")
    if signal_type == "has_region":
        if not value:
            return False
        normalized = str(value).strip().lower()
        return normalized not in ("", "no region selected", "none")
    # "boolean": pass the input through as-is.
    return bool(value)


def evaluate_criteria(pack: ConditionPack, inputs: dict[str, object]) -> dict[str, bool]:
    """Which of a pack's criteria are met, from the inputs its signals read
    (AC-048). Always returns every entry of pack.criteria, met or missing; a
    criterion is met when any one of the signals its rule lists is true.
    """
    signal_values = {
        signal_name: _evaluate_signal(signal_config, inputs)
        for signal_name, signal_config in pack.signals.items()
    }
    return {
        criterion: any(signal_values[signal] for signal in pack.rules[criterion])
        for criterion in pack.criteria
    }
