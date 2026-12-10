"""Picks up a newly supplied condition-pack configuration (US-020, AC-049): a second
condition is a new configuration file dropped alongside axspa.json in
app/conditions/packs/, with no change needed to the axSpA pack module, the generic
loader, or any other core application code to have the engine use it.

Nothing here names axSpA, or any other condition: it only reads whichever *.json
configuration file in app/conditions/packs/ was supplied most recently, through the
already-generic app/conditions/loader.py.
"""

from pathlib import Path

from app.conditions.loader import ConditionPack, load_condition_pack

_PACKS_DIR = Path(__file__).parent / "packs"

# The pack shipped with this engine by default (US-020): while its own configuration
# file (axspa.json) is the only, or the most recently supplied, one in
# app/conditions/packs/, nothing here overrides it (app/scoring.py keeps using it
# exactly as before, AC-048).
_DEFAULT_PACK_STEM = "axspa"


def resolve_override_pack() -> ConditionPack | None:
    """The newly supplied condition pack to score with instead of the default axSpA
    one, or None when none has been supplied (AC-049).

    Reread fresh on every call: whichever *.json file in app/conditions/packs/ was
    modified most recently decides. While that is still axspa.json's own file, this
    returns None and app/scoring.py's axSpA-specific engine is used unchanged; once a
    differently named configuration file lands there (or replaces the newest one), it
    is loaded and returned here, picked up on the very next scoring request with no
    change to any other module.
    """
    candidates = sorted(_PACKS_DIR.glob("*.json"), key=lambda path: path.stat().st_mtime)
    if not candidates:
        return None
    newest = candidates[-1]
    if newest.stem == _DEFAULT_PACK_STEM:
        return None
    return load_condition_pack(newest)
