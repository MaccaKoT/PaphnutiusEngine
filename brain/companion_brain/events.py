"""World events: the input of the brain (what Layer 1 would publish on the event bus)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

EVENT_TYPES = ("poi_in_view", "player_behavior", "ambient")


class EventError(ValueError):
    pass


@dataclass
class WorldEvent:
    t: float                      # game time in seconds
    type: str                     # poi_in_view | player_behavior | ambient
    id: str                       # behaviour / ambient id, or the POI tag
    subject: str = ""             # what it is about, e.g. "old_bridge"
    tags: list[str] = field(default_factory=list)  # GameplayTags on the object
    in_view: bool = True          # inside vision cone and LOS trace passed
    distance_m: float | None = None
    details: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "WorldEvent":
        for key in ("t", "type", "id"):
            if key not in d:
                raise EventError(f"event is missing required field '{key}': {d}")
        if d["type"] not in EVENT_TYPES:
            raise EventError(f"unknown event type '{d['type']}', expected one of {EVENT_TYPES}")
        tags = list(d.get("tags", []))
        if d["type"] == "poi_in_view" and not tags:
            tags = [str(d["id"])]  # for POIs the id is the main GameplayTag
        return cls(
            t=float(d["t"]), type=d["type"], id=str(d["id"]),
            subject=str(d.get("subject", "")), tags=tags,
            in_view=bool(d.get("in_view", True)),
            distance_m=None if d.get("distance_m") is None else float(d["distance_m"]),
            details=dict(d.get("details", {})),
        )

    def brief(self) -> dict:
        """Compact JSON-safe form used in prompts and memory."""
        out: dict[str, Any] = {"t": self.t, "type": self.type, "id": self.id}
        if self.subject:
            out["subject"] = self.subject
        if self.distance_m is not None:
            out["distance_m"] = self.distance_m
        if self.type == "poi_in_view":
            out["in_view"] = self.in_view
        if self.details:
            out["details"] = self.details
        return out


@dataclass
class Scenario:
    name: str
    description: str
    events: list[WorldEvent]


def load_scenario(path: str) -> Scenario:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    events = sorted((WorldEvent.from_dict(e) for e in raw.get("events", [])), key=lambda e: e.t)
    if not events:
        raise EventError(f"scenario {path} has no events")
    return Scenario(name=raw.get("name", path), description=raw.get("description", ""), events=events)
