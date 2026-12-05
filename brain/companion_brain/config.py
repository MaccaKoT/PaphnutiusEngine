"""Static configuration: whitelists, rule table and limiter settings.

Everything the LLM is allowed to return is listed here. Anything outside these
lists is rejected by `validation.py` and replaced by a fallback phrase.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# --- What the model may output (whitelists) --------------------------------
EMOTIONS = ("neutral", "happy", "worried", "curious", "amused", "excited", "calm", "teasing")
GESTURES = ("none", "point", "wave", "beckon", "shrug", "lean_in", "look_around", "hug_self")
LOOK_AT = ("player", "subject", "horizon", "ground", "none")

MAX_TEXT_CHARS = 140
MAX_SENTENCES = 2

# --- Rule table: GameplayTag / behaviour / ambient id -> base weight -------
# category decides which cooldown applies; hint is given to the LLM as the
# "reason to speak" so it knows *why* the rule layer woke it up.
POI_RULES = {
    "Commentable.Bridge.Fragile": {"weight": 0.80, "hint": "a bridge that looks fragile"},
    "Commentable.Building.Abandoned": {"weight": 0.80, "hint": "an abandoned house that could be entered"},
    "Commentable.Landmark.Viewpoint": {"weight": 0.65, "hint": "a nice viewpoint"},
    "Commentable.Prop.Generic": {"weight": 0.25, "hint": "an ordinary prop, nothing special"},
}
BEHAVIOR_RULES = {
    # event.details.duration_s must be >= min_value
    "idle_at_edge": {"weight": 0.90, "field": "duration_s", "min_value": 8.0,
                     "hint": "the player has been standing at a cliff edge for a long time"},
    # event.details.passed_pois must be >= min_value
    "rushing_past_pois": {"weight": 0.75, "field": "passed_pois", "min_value": 3,
                          "hint": "the player is walking past everything without stopping, as if rushing to work"},
}
AMBIENT_RULES = {
    "wind_rising": {"weight": 0.60, "hint": "the wind is getting stronger, leaves are rustling"},
}

SCORE_THRESHOLD = 0.45  # below this the companion stays silent


@dataclass
class LimiterConfig:
    """Anti-annoyance settings (all times in seconds of game time)."""

    min_gap_s: float = 8.0          # minimum pause between any two phrases
    max_per_minute: int = 3         # phrases-per-minute hard limit
    subject_cooldown_s: float = 120.0  # do not comment on the same subject again for this long
    category_cooldown_s: dict = field(default_factory=lambda: {
        "poi": 25.0, "behavior": 45.0, "ambient": 60.0,
    })
    memory_size: int = 5            # last N events kept as context for the LLM
