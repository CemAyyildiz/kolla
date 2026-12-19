"""Minimal OpenAI-compatible chat client.

Gemini, Groq, Ollama and most hosted gateways speak this protocol, so switching
provider is a matter of three environment variables.
"""

import base64
import json
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from ..config import Settings

log = logging.getLogger(__name__)
RETRYABLE = {408, 409, 429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    pass


@dataclass
class Provider:
    base_url: str
    api_key: str
    model: str
    reasoning_effort: str = ""


class LLMClient:
    def __init__(
        self,
        providers: list[Provider],
        timeout: float = 30.0,
        attempts: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.providers = providers
        self.attempts = attempts
        self._sleep = sleep
        self._http = httpx.Client(timeout=timeout, transport=transport)

    @classmethod
    def from_settings(cls, s: Settings) -> "LLMClient":
        providers = []
        if s.llm_configured:
            providers.append(
                Provider(s.llm_base_url, s.llm_api_key, s.llm_model, s.llm_reasoning_effort)
            )
        if s.llm_fallback_base_url and s.llm_fallback_model:
            providers.append(
                Provider(
                    s.llm_fallback_base_url,
                    s.llm_fallback_api_key,
                    s.llm_fallback_model,
                    s.llm_fallback_reasoning_effort,
                )
            )
        return cls(providers, timeout=s.llm_timeout_s)

    @property
    def configured(self) -> bool:
        return bool(self.providers)

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        """Return the assistant message. Tries each provider in order, with retries."""
        if not self.providers:
            raise LLMError("LLM sağlayıcısı yapılandırılmamış (LLM_BASE_URL, LLM_MODEL)")
        last = "unknown error"
        for provider in self.providers:
            for attempt in range(self.attempts):
                try:
                    return self._call(provider, messages, tools)
                except _Retry as exc:
                    last = str(exc)
                    log.warning(
                        "LLM attempt %s on %s failed: %s", attempt + 1, provider.model, last
                    )
                    if attempt + 1 < self.attempts:
                        self._sleep(2**attempt)
                except LLMError as exc:
                    last = str(exc)
                    break
        raise LLMError(last)

    def _call(self, provider: Provider, messages: list[dict], tools: list[dict] | None) -> dict:
        body: dict = {"model": provider.model, "messages": messages, "temperature": 0.1}
        if provider.reasoning_effort:
            # Thinking models can take 30 s+ per turn by default; an alert cannot wait that long.
            body["reasoning_effort"] = provider.reasoning_effort
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        headers = {"Authorization": f"Bearer {provider.api_key}"} if provider.api_key else {}
        try:
            response = self._http.post(
                provider.base_url.rstrip("/") + "/chat/completions", json=body, headers=headers
            )
        except httpx.HTTPError as exc:
            raise _Retry(f"network error: {type(exc).__name__}") from exc
        if response.status_code in RETRYABLE:
            raise _Retry(f"HTTP {response.status_code}")
        if response.status_code >= 400:
            raise LLMError(f"HTTP {response.status_code}: {response.text[:200]}")
        try:
            message = response.json()["choices"][0]["message"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise _Retry("malformed response") from exc
        if not isinstance(message, dict):
            raise _Retry("malformed response")
        return message


class _Retry(LLMError):
    pass


def image_part(jpeg: bytes) -> dict:
    encoded = base64.b64encode(jpeg).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded}"}}


def parse_json(text: str | None) -> dict:
    """Pull the first JSON object out of a model reply, tolerating code fences and prose."""
    if not text:
        raise LLMError("model returned no content")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise LLMError("model reply contained no JSON object")
    try:
        value = json.loads(match.group(0))
    except ValueError as exc:
        raise LLMError("model reply was not valid JSON") from exc
    if not isinstance(value, dict):
        raise LLMError("model reply was not a JSON object")
    return value
