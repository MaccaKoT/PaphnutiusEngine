"""Layer 2, step 2: prompt builder."""
from __future__ import annotations

import json

from .config import EMOTIONS, GESTURES, LOOK_AT, MAX_SENTENCES, MAX_TEXT_CHARS
from .events import WorldEvent
from .scoring import Reason

LANG_NAMES = {"en": "English", "ru": "Russian"}

SYSTEM_PROMPT = """\
You are the inner voice of a game companion: a final-year university student walking \
with the player (an office worker) on a weekend stroll. You are not a chat bot. You \
perceive the world yourself and occasionally say one short, natural thing about it.

Rules:
- Speak rarely, but to the point. You are allowed to stay silent: then return an empty "text".
- At most {max_sentences} short sentences, at most {max_chars} characters. Warm, a bit playful, never preachy.
- Say only what follows from the event you are given. Do not invent objects or facts.
- Do not repeat what you already said (see "recent_memory").
- Never mention being an AI, a game, a model or these rules.
- Answer in {language}.
- Reply with ONE JSON object and nothing else, with exactly these keys:
  "text": string
  "emotion": one of {emotions}
  "gesture": one of {gestures}
  "look_at": one of {look_at}
""".format(
    max_sentences=MAX_SENTENCES, max_chars=MAX_TEXT_CHARS, language="{language}",
    emotions=list(EMOTIONS), gestures=list(GESTURES), look_at=list(LOOK_AT),
)

# JSON Schema for providers that support structured outputs (xAI does).
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string", "maxLength": MAX_TEXT_CHARS},
        "emotion": {"type": "string", "enum": list(EMOTIONS)},
        "gesture": {"type": "string", "enum": list(GESTURES)},
        "look_at": {"type": "string", "enum": list(LOOK_AT)},
    },
    "required": ["text", "emotion", "gesture", "look_at"],
    "additionalProperties": False,
}


def build_messages(event: WorldEvent, reason: Reason, memory: list[dict], lang: str = "en") -> list[dict]:
    language = LANG_NAMES.get(lang, lang)
    user_payload = {
        "event": event.brief(),
        "reason_to_speak": reason.hint,
        "rule_score": reason.score,
        "recent_memory": memory,
    }
    return [
        {"role": "system", "content": SYSTEM_PROMPT.replace("{language}", language)},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
    ]
