"""Strict validation of the LLM answer.

The model must return exactly {text, emotion, gesture, look_at}. Anything else
is rejected and the caller falls back to a canned phrase.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .config import EMOTIONS, GESTURES, LOOK_AT, MAX_SENTENCES, MAX_TEXT_CHARS

KEYS = {"text", "emotion", "gesture", "look_at"}
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_BAD_TEXT = re.compile(r"https?://|```|[\r\n\t<>{}\[\]]")


class ValidationError(ValueError):
    pass


@dataclass
class Utterance:
    text: str       # empty string = she chose to stay silent
    emotion: str
    gesture: str
    look_at: str

    def to_dict(self) -> dict:
        return {"text": self.text, "emotion": self.emotion, "gesture": self.gesture, "look_at": self.look_at}

    @property
    def silent(self) -> bool:
        return self.text == ""


def _sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s])


def parse_and_validate(raw: str) -> Utterance:
    if not isinstance(raw, str) or not raw.strip():
        raise ValidationError("empty response")
    cleaned = _FENCE.sub("", raw.strip()).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValidationError(f"not valid JSON: {e}") from e
    if not isinstance(data, dict):
        raise ValidationError("JSON root must be an object")
    keys = set(data)
    if keys != KEYS:
        raise ValidationError(f"keys must be exactly {sorted(KEYS)}, got {sorted(keys)}")
    for k in KEYS:
        if not isinstance(data[k], str):
            raise ValidationError(f"'{k}' must be a string")
    text = data["text"].strip()
    if len(text) > MAX_TEXT_CHARS:
        raise ValidationError(f"text longer than {MAX_TEXT_CHARS} chars")
    if _BAD_TEXT.search(text):
        raise ValidationError("text contains forbidden characters (links, markup, newlines)")
    if _sentences(text) > MAX_SENTENCES:
        raise ValidationError(f"text has more than {MAX_SENTENCES} sentences")
    if data["emotion"] not in EMOTIONS:
        raise ValidationError(f"emotion '{data['emotion']}' not in whitelist")
    if data["gesture"] not in GESTURES:
        raise ValidationError(f"gesture '{data['gesture']}' not in whitelist")
    if data["look_at"] not in LOOK_AT:
        raise ValidationError(f"look_at '{data['look_at']}' not in whitelist")
    return Utterance(text, data["emotion"], data["gesture"], data["look_at"])
