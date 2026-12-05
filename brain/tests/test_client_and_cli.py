import io
import json
import glob
import os
import urllib.error

import pytest

from companion_brain import grok_client
from companion_brain.__main__ import main
from companion_brain.grok_client import GrokClient, GrokError

SCEN = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "scenarios", "*.json")))


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def reply(content):
    return FakeResp(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


def test_missing_key_raises(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    with pytest.raises(GrokError):
        GrokClient()


def test_request_shape(monkeypatch):
    seen = {}

    def fake_urlopen(req, timeout):
        seen["url"] = req.full_url
        seen["auth"] = req.get_header("Authorization")
        seen["body"] = json.loads(req.data)
        return reply('{"ok": 1}')

    monkeypatch.setattr(grok_client.urllib.request, "urlopen", fake_urlopen)
    c = GrokClient(api_key="test-key", model="grok-x")
    assert c.complete([{"role": "user", "content": "hi"}]) == '{"ok": 1}'
    assert seen["url"] == "https://api.x.ai/v1/chat/completions"
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"]["model"] == "grok-x"
    assert seen["body"]["response_format"]["json_schema"]["schema"]["required"] == [
        "text", "emotion", "gesture", "look_at"]


def test_400_retries_without_schema(monkeypatch):
    calls = []

    def fake_urlopen(req, timeout):
        body = json.loads(req.data)
        calls.append("response_format" in body)
        if "response_format" in body:
            raise urllib.error.HTTPError(req.full_url, 400, "bad", {}, None)
        return reply("{}")

    monkeypatch.setattr(grok_client.urllib.request, "urlopen", fake_urlopen)
    assert GrokClient(api_key="k").complete([]) == "{}"
    assert calls == [True, False]


def test_http_and_network_errors_become_grokerror(monkeypatch):
    def boom_http(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 500, "x", {}, None)

    def boom_net(req, timeout):
        raise urllib.error.URLError("down")

    c = GrokClient(api_key="k")
    monkeypatch.setattr(grok_client.urllib.request, "urlopen", boom_http)
    with pytest.raises(GrokError):
        c.complete([])
    monkeypatch.setattr(grok_client.urllib.request, "urlopen", boom_net)
    with pytest.raises(GrokError):
        c.complete([])


def test_bad_body_shape(monkeypatch):
    monkeypatch.setattr(grok_client.urllib.request, "urlopen", lambda r, timeout: FakeResp(b'{"nope": 1}'))
    with pytest.raises(GrokError):
        GrokClient(api_key="k").complete([])


def test_cli_without_key_and_without_mock_fails(monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert main([SCEN[0]]) == 2
    assert "XAI_API_KEY" in capsys.readouterr().err


@pytest.mark.parametrize("path", SCEN)
@pytest.mark.parametrize("lang", ["en", "ru"])
def test_every_scenario_runs_in_mock_mode(path, lang, capsys):
    assert main([path, "--mock", "--lang", lang]) == 0
    out = capsys.readouterr().out
    assert "MOCK MODE" in out and "SAY (mock" in out


def test_cli_json_output(capsys):
    assert main([SCEN[0], "--mock", "--json"]) == 0
    for line in capsys.readouterr().out.strip().splitlines():
        row = json.loads(line)
        assert row["source"] in ("mock", "silent", "fallback")
