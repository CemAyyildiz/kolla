import httpx
import pytest

from app.llm.client import LLMClient, LLMError, Provider, parse_json

OK = {"choices": [{"message": {"content": "merhaba"}}]}


def client_for(handler, providers=1):
    urls = [Provider(f"http://p{i}/v1", "k", f"m{i}") for i in range(providers)]
    return LLMClient(urls, sleep=lambda s: None, transport=httpx.MockTransport(handler))


def test_retries_rate_limits_then_succeeds():
    statuses = iter([429, 503, 200])

    def handler(request):
        code = next(statuses)
        return httpx.Response(code, json=OK if code == 200 else {})

    assert client_for(handler).chat([{"role": "user", "content": "x"}])["content"] == "merhaba"


def test_falls_back_to_second_provider():
    def handler(request):
        if request.url.host == "p0":
            return httpx.Response(429)
        return httpx.Response(200, json=OK)

    assert client_for(handler, providers=2).chat([])["content"] == "merhaba"


def test_client_error_is_not_retried():
    seen = []

    def handler(request):
        seen.append(1)
        return httpx.Response(400, text="bad request")

    with pytest.raises(LLMError, match="HTTP 400"):
        client_for(handler).chat([])
    assert len(seen) == 1


def test_network_failure_and_garbage_body_end_in_llm_error():
    def boom(request):
        raise httpx.ConnectError("down")

    with pytest.raises(LLMError):
        client_for(boom).chat([])
    with pytest.raises(LLMError):
        client_for(lambda r: httpx.Response(200, text="<html>")).chat([])
    with pytest.raises(LLMError):
        client_for(lambda r: httpx.Response(200, json={"choices": []})).chat([])


def test_unconfigured_client_fails_loudly():
    with pytest.raises(LLMError, match="yapılandırılmamış"):
        LLMClient([]).chat([])


def test_api_key_is_sent_as_bearer_and_tools_are_forwarded():
    captured = {}

    def handler(request):
        captured["auth"] = request.headers.get("authorization")
        captured["body"] = request.read()
        return httpx.Response(200, json=OK)

    client_for(handler).chat([], tools=[{"type": "function", "function": {"name": "t"}}])
    assert captured["auth"] == "Bearer k"
    assert b'"tool_choice":"auto"' in captured["body"].replace(b" ", b"")


def test_parse_json_tolerates_fences_and_rejects_junk():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('Sure: {"a": {"b": 2}} done') == {"a": {"b": 2}}
    for junk in ("", None, "no json", "{broken", "[1, 2]"):
        with pytest.raises(LLMError):
            parse_json(junk)


def test_reasoning_effort_is_sent_only_when_configured():
    bodies = []

    def handler(request):
        bodies.append(request.read())
        return httpx.Response(200, json=OK)

    transport = httpx.MockTransport(handler)
    LLMClient([Provider("http://p/v1", "k", "m")], transport=transport).chat([])
    LLMClient([Provider("http://p/v1", "k", "m", "low")], transport=transport).chat([])
    assert b"reasoning_effort" not in bodies[0]
    assert b'"reasoning_effort":"low"' in bodies[1].replace(b" ", b"")
