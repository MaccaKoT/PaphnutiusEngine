from companion_brain.events import EventError, WorldEvent
from companion_brain.scoring import score_event


def ev(**kw):
    base = dict(t=0, type="poi_in_view", id="Commentable.Bridge.Fragile", subject="b")
    base.update(kw)
    return WorldEvent.from_dict(base)


def test_fragile_bridge_in_view_fires():
    r = score_event(ev(distance_m=8))
    assert r.fired and r.category == "poi" and r.score == 0.8


def test_generic_prop_stays_silent():
    r = score_event(ev(id="Commentable.Prop.Generic"))
    assert not r.fired and "below threshold" in r.why_not


def test_out_of_view_and_far_is_weaker():
    near = score_event(ev(distance_m=8)).score
    far = score_event(ev(distance_m=35, in_view=False)).score
    assert far < near
    assert not score_event(ev(distance_m=35, in_view=False)).fired


def test_unknown_tag_no_rule():
    r = score_event(ev(id="Commentable.Nothing"))
    assert not r.fired and r.why_not == "no rule for these tags"


def test_idle_at_edge_needs_duration():
    short = score_event(ev(type="player_behavior", id="idle_at_edge", details={"duration_s": 3}))
    long_ = score_event(ev(type="player_behavior", id="idle_at_edge", details={"duration_s": 20}))
    assert not short.fired and long_.fired and long_.category == "behavior"
    assert long_.score <= 1.0


def test_rushing_needs_three_pois():
    assert not score_event(ev(type="player_behavior", id="rushing_past_pois", details={"passed_pois": 2})).fired
    assert score_event(ev(type="player_behavior", id="rushing_past_pois", details={"passed_pois": 3})).fired


def test_wind_intensity_matters():
    weak = score_event(ev(type="ambient", id="wind_rising", details={"intensity": 0.3}))
    strong = score_event(ev(type="ambient", id="wind_rising", details={"intensity": 0.9}))
    assert not weak.fired and strong.fired and strong.category == "ambient"


def test_event_validation():
    import pytest
    with pytest.raises(EventError):
        WorldEvent.from_dict({"t": 0, "type": "nope", "id": "x"})
    with pytest.raises(EventError):
        WorldEvent.from_dict({"type": "ambient", "id": "x"})
