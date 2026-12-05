"""Fallback phrase bank, used when the API fails or returns something invalid.

These are hand-written canned lines, not model output. They keep the companion
alive offline and keep the game running when the network or the model misbehaves.
"""
from __future__ import annotations

from .validation import Utterance

# id (behaviour / ambient id or GameplayTag) -> {lang: [ (text, emotion, gesture, look_at), ... ]}
BANK = {
    "idle_at_edge": {
        "en": [("Hey... are you okay? You've been standing there a while.", "worried", "lean_in", "player"),
               ("Take your time. I'm right here.", "calm", "none", "player")],
        "ru": [("Эй... ты в порядке? Ты уже давно тут стоишь.", "worried", "lean_in", "player"),
               ("Не торопись. Я рядом.", "calm", "none", "player")],
    },
    "rushing_past_pois": {
        "en": [("We're on a walk, you know. Not on our way to the office.", "teasing", "shrug", "player"),
               ("Slow down, there's no meeting at the end of this path.", "amused", "wave", "player")],
        "ru": [("Мы вообще-то гуляем. А не опаздываем в офис.", "teasing", "shrug", "player"),
               ("Помедленнее, в конце тропинки нет никакого совещания.", "amused", "wave", "player")],
    },
    "wind_rising": {
        "en": [("The wind is picking up.", "calm", "hug_self", "horizon"),
               ("Listen to the leaves.", "curious", "look_around", "horizon")],
        "ru": [("Ветер крепчает.", "calm", "hug_self", "horizon"),
               ("Слышишь, как шелестит листва?", "curious", "look_around", "horizon")],
    },
    "Commentable.Bridge.Fragile": {
        "en": [("That bridge looks shaky. Want me to go first?", "worried", "point", "subject")],
        "ru": [("Этот мост выглядит хрупко. Давай я пройду первой?", "worried", "point", "subject")],
    },
    "Commentable.Building.Abandoned": {
        "en": [("That house looks abandoned. Come here, quick!", "excited", "beckon", "subject")],
        "ru": [("Кажется, этот дом заброшен. Иди сюда скорее!", "excited", "beckon", "subject")],
    },
    "Commentable.Landmark.Viewpoint": {
        "en": [("Look at that view.", "happy", "point", "subject")],
        "ru": [("Смотри, какой вид.", "happy", "point", "subject")],
    },
}
GENERIC = {
    "en": ("Hm, interesting.", "curious", "look_around", "subject"),
    "ru": ("Хм, интересно.", "curious", "look_around", "subject"),
}


class FallbackBank:
    def __init__(self) -> None:
        self._counters: dict[str, int] = {}

    def pick(self, key: str, lang: str = "en") -> Utterance:
        options = BANK.get(key, {}).get(lang) or BANK.get(key, {}).get("en")
        if not options:
            text, emo, ges, look = GENERIC.get(lang, GENERIC["en"])
        else:
            i = self._counters.get(key, 0)
            self._counters[key] = i + 1
            text, emo, ges, look = options[i % len(options)]
        return Utterance(text, emo, ges, look)
