"""Layer 2 orchestrator: event in -> decision out."""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import LimiterConfig, SCORE_THRESHOLD
from .events import WorldEvent
from .fallback import FallbackBank
from .limiter import Limiter, Memory
from .prompt import build_messages
from .scoring import score_event
from .validation import Utterance, ValidationError, parse_and_validate


@dataclass
class Decision:
    t: float
    event: dict
    speak: bool
    source: str                 # "grok" | "mock" | "fallback" | "silent"
    score: float = 0.0
    reason: str = ""            # why silent / why fallback was used
    utterance: Utterance | None = None

    def to_dict(self) -> dict:
        return {"t": self.t, "event": self.event, "speak": self.speak, "source": self.source,
                "score": self.score, "reason": self.reason,
                "utterance": self.utterance.to_dict() if self.utterance else None}


class CompanionBrain:
    """client must provide `complete(messages) -> str` (GrokClient or MockClient)."""

    def __init__(self, client, lang: str = "en", limiter_config: LimiterConfig | None = None,
                 threshold: float = SCORE_THRESHOLD):
        self.client = client
        self.lang = lang
        self.threshold = threshold
        self.limiter = Limiter(limiter_config)
        self.memory = Memory(self.limiter.cfg.memory_size)
        self.fallback = FallbackBank()

    def handle(self, event: WorldEvent) -> Decision:
        brief = event.brief()
        reason = score_event(event, self.threshold)

        def silent(why: str) -> Decision:
            self.memory.add(brief, None)
            return Decision(event.t, brief, False, "silent", reason.score, why)

        # 1. rule trigger + scoring
        if not reason.fired:
            return silent(reason.why_not)
        # 2. anti-annoyance limiter (before spending an API call)
        ok, why = self.limiter.check(reason.category, event.subject, event.t)
        if not ok:
            return silent(why)
        # 3. LLM call, with fallback on any failure or invalid answer
        source, note = self.client.name, ""
        try:
            raw = self.client.complete(build_messages(event, reason, self.memory.as_list(), self.lang))
            utt = parse_and_validate(raw)
        except ValidationError as e:
            utt, source, note = self._fallback(event), "fallback", f"invalid model output: {e}"
        except Exception as e:  # network, HTTP, timeout, ...
            utt, source, note = self._fallback(event), "fallback", f"API failure: {e}"
        # 4. model may choose silence
        if utt.silent:
            return silent("the model chose to stay silent")
        self.limiter.record(reason.category, event.subject, event.t)
        self.memory.add(brief, utt.text)
        return Decision(event.t, brief, True, source, reason.score, note, utt)

    def _fallback(self, event: WorldEvent) -> Utterance:
        key = event.id
        return self.fallback.pick(key, self.lang)

    def run(self, events: list[WorldEvent]) -> list[Decision]:
        return [self.handle(e) for e in sorted(events, key=lambda e: e.t)]
