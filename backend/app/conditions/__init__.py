"""Condition packs (US-020): a condition's detection signals, criteria and rules live
entirely in a JSON configuration file under app/conditions/packs/, loaded by
app/conditions/loader.py. Core application code (app/scoring.py) only ever talks to
the generic ConditionPack this package returns, so a new condition is a configuration
file to add, not a code change (AC-049).
"""

from app.conditions.loader import (
    ConditionPack,
    ConditionPackConfigError,
    evaluate_criteria,
    load_condition_pack,
)

__all__ = [
    "ConditionPack",
    "ConditionPackConfigError",
    "evaluate_criteria",
    "load_condition_pack",
]
