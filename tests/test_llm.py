"""LLM layer tests with a fake client: no network, no key, no quota used."""
from types import SimpleNamespace

import httpx
import openai
import pytest
from openai.types.chat import ChatCompletion

from backend.llm import LLM, QuotaError

MESSAGES = [{"role": "user", "content": "Classify this deviation."}]


def _completion(text):
    return ChatCompletion.model_validate({
        "id": "x", "object": "chat.completion", "created": 0, "model": "fake",
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
    })


class FakeClient:
    """Stands in for openai.OpenAI: counts calls and returns a canned answer (or raises)."""

    def __init__(self, result):
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.result = result

    def _create(self, **request):
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "fake-model")


def test_second_identical_call_comes_from_cache(env, tmp_path):
    client = FakeClient(_completion("major"))
    llm = LLM("groq", client=client, cache_dir=tmp_path)
    first = llm.chat(MESSAGES, prompt_version="v1")
    second = llm.chat(MESSAGES, prompt_version="v1")
    assert client.calls == 1
    assert first[0]["content"] == second[0]["content"] == "major"
    assert second[1] == {"prompt_tokens": 12, "completion_tokens": 3}  # tokens survive the cache
    assert (first[2], second[2]) == (False, True)


def test_new_prompt_version_is_a_cache_miss(env, tmp_path):
    client = FakeClient(_completion("major"))
    llm = LLM("groq", client=client, cache_dir=tmp_path)
    llm.chat(MESSAGES, prompt_version="v1")
    llm.chat(MESSAGES, prompt_version="v2")
    assert client.calls == 2


def test_rate_limit_after_retries_raises_clear_error(env, tmp_path):
    response = httpx.Response(429, request=httpx.Request("POST", "http://fake"))
    client = FakeClient(openai.RateLimitError("quota", response=response, body=None))
    with pytest.raises(QuotaError, match="LLM_PROVIDER"):
        LLM("groq", client=client, cache_dir=tmp_path).chat(MESSAGES)
    assert not list(tmp_path.iterdir())  # failures are never cached


def test_missing_model_names_the_setting(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "")  # an existing (empty) value is not overridden by .env
    with pytest.raises(RuntimeError, match="GROQ_MODEL"):
        LLM("groq")


def test_ollama_uses_the_openai_compatible_path(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "fake-model")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434/")
    assert str(LLM("ollama").client.base_url) == "http://localhost:11434/v1/"
