"""Offline stand-in for the Grok client (`--mock`).

NOT a model. It returns a fixed phrase per event id so the whole pipeline
(scoring -> prompt -> validation -> limiter) can run without an API key.
Every result produced through it is labelled source="mock".
"""
from __future__ import annotations

import json

MOCK_LINES = {
    "en": {
        "Commentable.Bridge.Fragile": ("This bridge looks fragile. Want me to try first?", "worried", "point", "subject"),
        "Commentable.Building.Abandoned": ("I think that house is abandoned. Come over here!", "excited", "beckon", "subject"),
        "Commentable.Landmark.Viewpoint": ("Wow, look at that view.", "happy", "point", "subject"),
        "idle_at_edge": ("Hey, is everything alright? You've been quiet for a while.", "worried", "lean_in", "player"),
        "rushing_past_pois": ("You know we're out for a walk, not at work, right?", "teasing", "shrug", "player"),
        "wind_rising": ("The wind is getting stronger. It's so fresh.", "calm", "hug_self", "horizon"),
    },
    "ru": {
        "Commentable.Bridge.Fragile": ("Этот мост выглядит хрупко. Давай я попробую первой?", "worried", "point", "subject"),
        "Commentable.Building.Abandoned": ("Кажется, этот дом заброшен. Иди сюда скорее!", "excited", "beckon", "subject"),
        "Commentable.Landmark.Viewpoint": ("Ого, какой вид.", "happy", "point", "subject"),
        "idle_at_edge": ("Эй, всё в порядке? Ты давно молчишь.", "worried", "lean_in", "player"),
        "rushing_past_pois": ("Мы вообще-то гуляем, а не на работе.", "teasing", "shrug", "player"),
        "wind_rising": ("А ветер крепчает. Как свежо стало.", "calm", "hug_self", "horizon"),
    },
}


class MockClient:
    name = "mock"

    def __init__(self, lang: str = "en"):
        self.lang = lang if lang in MOCK_LINES else "en"

    def complete(self, messages: list[dict]) -> str:
        payload = json.loads(messages[-1]["content"])
        event = payload["event"]
        # POI events carry their id as the GameplayTag, others carry the behaviour id.
        line = MOCK_LINES[self.lang].get(event["id"])
        if line is None:
            line = ("", "neutral", "none", "none")  # nothing to say -> stay silent
        text, emotion, gesture, look_at = line
        return json.dumps({"text": text, "emotion": emotion, "gesture": gesture, "look_at": look_at},
                          ensure_ascii=False)
