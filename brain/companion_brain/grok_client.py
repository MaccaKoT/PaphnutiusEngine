"""Minimal client for the xAI API (OpenAI-compatible chat completions).

Standard library only. Endpoint: https://api.x.ai/v1/chat/completions
Key is read from the XAI_API_KEY environment variable and never stored.
Model: XAI_MODEL env var, default "grok-4.7" (see https://docs.x.ai/docs/models).
For lower latency in a real-time game consider a non-reasoning model, e.g.
XAI_MODEL=grok-4.20-0309-non-reasoning.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .prompt import RESPONSE_SCHEMA

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4.7"


class GrokError(RuntimeError):
    """Any failure talking to the API (network, HTTP error, unexpected body)."""


class GrokClient:
    name = "grok"

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 base_url: str | None = None, timeout: float = 6.0, temperature: float = 0.8):
        self.api_key = api_key or os.environ.get("XAI_API_KEY", "")
        if not self.api_key:
            raise GrokError("XAI_API_KEY is not set (use --mock to run without a key)")
        self.model = model or os.environ.get("XAI_MODEL", DEFAULT_MODEL)
        self.base_url = (base_url or os.environ.get("XAI_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.timeout = timeout
        self.temperature = temperature

    def build_payload(self, messages: list[dict], structured: bool = True) -> dict:
        payload = {"model": self.model, "messages": messages,
                   "temperature": self.temperature, "max_tokens": 200, "stream": False}
        if structured:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "companion_utterance", "schema": RESPONSE_SCHEMA, "strict": True},
            }
        return payload

    def _post(self, payload: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def complete(self, messages: list[dict]) -> str:
        try:
            try:
                body = self._post(self.build_payload(messages, structured=True))
            except urllib.error.HTTPError as e:
                if e.code != 400:
                    raise
                # model/endpoint may not support json_schema: retry once with plain JSON prompt;
                # validation.py still enforces the schema strictly.
                body = self._post(self.build_payload(messages, structured=False))
            return body["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            raise GrokError(f"HTTP {e.code} from API") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise GrokError(f"network error: {e}") from e
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as e:
            raise GrokError(f"unexpected response shape: {e}") from e
