import json

import pytest

from companion_brain.validation import ValidationError, parse_and_validate

GOOD = {"text": "Want me to go first?", "emotion": "worried", "gesture": "point", "look_at": "subject"}


def dump(**over):
    d = dict(GOOD)
    d.update(over)
    return json.dumps(d)


def test_valid():
    u = parse_and_validate(dump())
    assert u.text == "Want me to go first?" and u.emotion == "worried" and not u.silent


def test_fenced_json_is_accepted():
    assert parse_and_validate("```json\n" + dump() + "\n```").gesture == "point"


def test_empty_text_means_silence():
    assert parse_and_validate(dump(text="")).silent


@pytest.mark.parametrize("raw", [
    "", "   ", "not json", "[1,2]", '"text"',
    dump(emotion="furious"), dump(gesture="backflip"), dump(look_at="camera"),
    dump(text="x" * 141), dump(text="One. Two. Three."), dump(text="see https://x.ai"),
    dump(text="line\nbreak"), dump(text="use {braces}"),
])
def test_invalid(raw):
    with pytest.raises(ValidationError):
        parse_and_validate(raw)


def test_extra_and_missing_keys_rejected():
    d = dict(GOOD, extra="x")
    with pytest.raises(ValidationError):
        parse_and_validate(json.dumps(d))
    d = dict(GOOD)
    del d["gesture"]
    with pytest.raises(ValidationError):
        parse_and_validate(json.dumps(d))


def test_non_string_value_rejected():
    with pytest.raises(ValidationError):
        parse_and_validate(dump(text=5))


def test_russian_text_ok():
    assert parse_and_validate(dump(text="Кажется, этот дом заброшен.")).text.startswith("Кажется")
