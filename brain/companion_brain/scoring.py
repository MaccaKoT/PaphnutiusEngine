"""Layer 2, step 1: rule-based trigger + reason scoring.

Cheap and deterministic. The LLM is only called when a rule fires and the score
passes the threshold; most events never reach it.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import AMBIENT_RULES, BEHAVIOR_RULES, POI_RULES, SCORE_THRESHOLD
from .events import WorldEvent


@dataclass
class Reason:
    category: str      # poi | behavior | ambient  (selects the cooldown)
    score: float
    hint: str          # human-readable reason handed to the LLM
    fired: bool        # did a rule match and the score pass the threshold?
    why_not: str = ""  # explanation when fired is False


def _distance_factor(distance_m: float | None) -> float:
    """1.0 within 10 m, falling linearly to 0.4 at 30 m and beyond."""
    if distance_m is None or distance_m <= 10:
        return 1.0
    if distance_m >= 30:
        return 0.4
    return 1.0 - 0.6 * (distance_m - 10) / 20


def score_event(event: WorldEvent, threshold: float = SCORE_THRESHOLD) -> Reason:
    if event.type == "poi_in_view":
        rules = [POI_RULES[t] for t in event.tags if t in POI_RULES]
        if not rules:
            return Reason("poi", 0.0, "", False, "no rule for these tags")
        rule = max(rules, key=lambda r: r["weight"])
        score = rule["weight"] * (1.0 if event.in_view else 0.5) * _distance_factor(event.distance_m)
        category, hint = "poi", rule["hint"]
    elif event.type == "player_behavior":
        rule = BEHAVIOR_RULES.get(event.id)
        if rule is None:
            return Reason("behavior", 0.0, "", False, f"no rule for behaviour '{event.id}'")
        value = event.details.get(rule["field"], 0)
        if value < rule["min_value"]:
            return Reason("behavior", 0.0, rule["hint"], False,
                          f"{rule['field']}={value} is below {rule['min_value']}")
        # longer / stronger behaviour pushes the score up, capped at 1.0
        score = min(1.0, rule["weight"] * (1 + 0.1 * (value / rule["min_value"] - 1)))
        category, hint = "behavior", rule["hint"]
    else:  # ambient
        rule = AMBIENT_RULES.get(event.id)
        if rule is None:
            return Reason("ambient", 0.0, "", False, f"no rule for ambient '{event.id}'")
        intensity = float(event.details.get("intensity", 1.0))
        score = rule["weight"] * max(0.0, min(1.0, intensity))
        category, hint = "ambient", rule["hint"]

    score = round(score, 3)
    if score < threshold:
        return Reason(category, score, hint, False, f"score {score} below threshold {threshold}")
    return Reason(category, score, hint, True)
