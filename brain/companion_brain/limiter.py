"""Anti-annoyance: cooldowns, phrases-per-minute limit and last-N event memory."""
from __future__ import annotations

from collections import deque

from .config import LimiterConfig


class Limiter:
    def __init__(self, config: LimiterConfig | None = None):
        self.cfg = config or LimiterConfig()
        self._spoken_at: deque[float] = deque()          # timestamps of recent phrases
        self._last_by_category: dict[str, float] = {}
        self._last_by_subject: dict[str, float] = {}

    def check(self, category: str, subject: str, now: float) -> tuple[bool, str]:
        """Return (allowed, reason). Does not change state."""
        cfg = self.cfg
        recent = [t for t in self._spoken_at if now - t < 60.0]
        if len(recent) >= cfg.max_per_minute:
            return False, f"phrases-per-minute limit ({cfg.max_per_minute}) reached"
        if self._spoken_at and now - self._spoken_at[-1] < cfg.min_gap_s:
            return False, f"min gap {cfg.min_gap_s}s since the last phrase"
        cat_cd = cfg.category_cooldown_s.get(category, 0.0)
        last_cat = self._last_by_category.get(category)
        if last_cat is not None and now - last_cat < cat_cd:
            return False, f"'{category}' cooldown ({cat_cd}s)"
        if subject:
            last_sub = self._last_by_subject.get(subject)
            if last_sub is not None and now - last_sub < cfg.subject_cooldown_s:
                return False, f"already commented on '{subject}' recently"
        return True, ""

    def record(self, category: str, subject: str, now: float) -> None:
        """Call after a phrase was actually spoken."""
        self._spoken_at.append(now)
        while self._spoken_at and now - self._spoken_at[0] >= 60.0:
            self._spoken_at.popleft()
        self._last_by_category[category] = now
        if subject:
            self._last_by_subject[subject] = now


class Memory:
    """Keeps the last N events (and what she said about them) as LLM context."""

    def __init__(self, size: int = 5):
        self._items: deque[dict] = deque(maxlen=size)

    def add(self, event_brief: dict, said: str | None) -> None:
        self._items.append({"event": event_brief, "she_said": said})

    def as_list(self) -> list[dict]:
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)
