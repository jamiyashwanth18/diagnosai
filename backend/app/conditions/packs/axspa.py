"""The axSpA condition pack (US-020, AC-048): its detection signals, criteria and
rules are read entirely from axspa.json, alongside this module. This module carries
no axSpA-specific logic itself - app/scoring.py only ever talks to the generic
ConditionPack that loading that file returns, so a second condition is a new
configuration file, not a change here or in app/scoring.py (AC-049).
"""

from pathlib import Path

from app.conditions.loader import ConditionPack, load_condition_pack

_CONFIG_PATH = Path(__file__).parent / "axspa.json"


def load() -> ConditionPack:
    """Load the axSpA pack from its configuration file. Raises
    ConditionPackConfigError if that file is missing or incomplete (AC-048).
    """
    return load_condition_pack(_CONFIG_PATH)


# Loaded once, at import time, like the model artifact it is paired with in
# app/scoring.py: nothing here depends on patient data.
PACK: ConditionPack = load()
