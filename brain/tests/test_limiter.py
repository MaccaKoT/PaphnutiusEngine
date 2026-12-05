from companion_brain.config import LimiterConfig
from companion_brain.limiter import Limiter, Memory


def test_min_gap():
    lim = Limiter(LimiterConfig(min_gap_s=8))
    assert lim.check("poi", "a", 0)[0]
    lim.record("poi", "a", 0)
    ok, why = lim.check("ambient", "b", 5)
    assert not ok and "min gap" in why
    assert lim.check("ambient", "b", 9)[0]


def test_category_cooldown():
    lim = Limiter(LimiterConfig(min_gap_s=1))
    lim.record("poi", "a", 0)
    ok, why = lim.check("poi", "other", 10)
    assert not ok and "cooldown" in why
    assert lim.check("poi", "other", 26)[0]


def test_subject_cooldown():
    lim = Limiter(LimiterConfig(min_gap_s=1, category_cooldown_s={"poi": 0}))
    lim.record("poi", "bridge", 0)
    assert not lim.check("poi", "bridge", 60)[0]
    assert lim.check("poi", "bridge", 121)[0]
    assert lim.check("poi", "house", 60)[0]


def test_phrases_per_minute():
    cfg = LimiterConfig(min_gap_s=1, max_per_minute=2, category_cooldown_s={}, subject_cooldown_s=0)
    lim = Limiter(cfg)
    lim.record("poi", "a", 0)
    lim.record("poi", "b", 10)
    ok, why = lim.check("poi", "c", 20)
    assert not ok and "per-minute" in why
    assert lim.check("poi", "c", 61)[0]


def test_memory_keeps_last_five():
    m = Memory(5)
    for i in range(8):
        m.add({"t": i}, f"line {i}" if i % 2 else None)
    items = m.as_list()
    assert len(m) == 5 and [x["event"]["t"] for x in items] == [3, 4, 5, 6, 7]
