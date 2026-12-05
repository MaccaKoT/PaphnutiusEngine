import json

import pytest

from companion_brain.brain import CompanionBrain
from companion_brain.events import WorldEvent
from companion_brain.mock_client import MockClient


class FakeClient:
    name = "grok"

    def __init__(self, answer=None, exc=None):
        self.answer, self.exc, self.calls, self.last_messages = answer, exc, 0, None

    def complete(self, messages):
        self.calls += 1
        self.last_messages = messages
        if self.exc:
            raise self.exc
        return self.answer


GOOD = json.dumps({"text": "Careful, that looks shaky.", "emotion": "worried",
                   "gesture": "point", "look_at": "subject"})


def bridge(t=0.0, subject="old_bridge"):
    return WorldEvent.from_dict({"t": t, "type": "poi_in_view", "id": "Commentable.Bridge.Fragile",
                                 "subject": subject, "distance_m": 8})


def test_llm_success_path():
    c = FakeClient(GOOD)
    d = CompanionBrain(c).handle(bridge())
    assert d.speak and d.source == "grok" and d.utterance.text.startswith("Careful")
    assert c.calls == 1


def test_prompt_contains_event_and_whitelists():
    c = FakeClient(GOOD)
    CompanionBrain(c).handle(bridge())
    sys_msg, user_msg = c.last_messages
    assert "worried" in sys_msg["content"] and "beckon" in sys_msg["content"]
    payload = json.loads(user_msg["content"])
    assert payload["event"]["id"] == "Commentable.Bridge.Fragile"
    assert "fragile" in payload["reason_to_speak"] and payload["recent_memory"] == []


def test_below_threshold_never_calls_api():
    c = FakeClient(GOOD)
    e = WorldEvent.from_dict({"t": 0, "type": "poi_in_view", "id": "Commentable.Prop.Generic", "subject": "x"})
    d = CompanionBrain(c).handle(e)
    assert not d.speak and d.source == "silent" and c.calls == 0


def test_api_failure_uses_fallback():
    d = CompanionBrain(FakeClient(exc=RuntimeError("boom"))).handle(bridge())
    assert d.speak and d.source == "fallback" and "API failure" in d.reason
    assert "bridge" in d.utterance.text.lower()


@pytest.mark.parametrize("answer", ["garbage", '{"text":"hi","emotion":"rage","gesture":"none","look_at":"none"}'])
def test_invalid_output_uses_fallback(answer):
    d = CompanionBrain(FakeClient(answer)).handle(bridge())
    assert d.source == "fallback" and "invalid model output" in d.reason


def test_fallback_is_russian_on_request():
    d = CompanionBrain(FakeClient("garbage"), lang="ru").handle(bridge())
    assert "мост" in d.utterance.text.lower()


def test_model_may_stay_silent():
    silent = json.dumps({"text": "", "emotion": "neutral", "gesture": "none", "look_at": "none"})
    brain = CompanionBrain(FakeClient(silent))
    d = brain.handle(bridge())
    assert not d.speak and "silent" in d.reason
    # silence does not consume the phrase budget
    assert brain.limiter.check("poi", "old_bridge", 1.0)[0] is True


def test_limiter_blocks_before_api_call():
    c = FakeClient(GOOD)
    brain = CompanionBrain(c)
    brain.handle(bridge(0))
    d = brain.handle(bridge(3, subject="other_bridge"))
    assert not d.speak and "min gap" in d.reason and c.calls == 1


def test_memory_is_passed_and_capped():
    c = FakeClient(GOOD)
    brain = CompanionBrain(c)
    for i in range(8):
        brain.handle(bridge(i * 200.0, subject=f"b{i}"))
    mem = json.loads(c.last_messages[1]["content"])["recent_memory"]
    assert len(mem) == 5 and mem[-1]["she_said"] == "Careful, that looks shaky."


def test_mock_client_labels_source_and_runs():
    d = CompanionBrain(MockClient("en")).handle(bridge())
    assert d.source == "mock" and d.speak
