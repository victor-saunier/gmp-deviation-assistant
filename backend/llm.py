"""LLM layer: one OpenAI-compatible client for Gemini, Groq and Ollama, plus a disk cache.

All three providers accept the same "chat completions" request format, so a single client
with a different base URL, key and model per provider is enough. LLM_PROVIDER in .env picks one.
"""

import hashlib
import json
import os
from pathlib import Path

import openai
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / ".llm_cache"
TIMEOUT_S = 120  # a stuck request fails instead of hanging (default is 10 min)
OLLAMA_TIMEOUT_S = 600  # a local model on a laptop GPU can think for minutes in one step
OLLAMA_MAX_TOKENS = 4000  # caps one answer (qwen3 once looped for 10k thinking tokens); fits 12k ctx
MAX_RETRIES = 5  # the SDK retries 429 and 5xx with exponential backoff (and honours Retry-After)

# provider -> (base URL, env var holding the key, env var holding the model ID)
PROVIDERS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/",
               "GEMINI_API_KEY", "GEMINI_MODEL"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "GROQ_MODEL"),
    "ollama": (None, None, "OLLAMA_MODEL"),  # base URL comes from OLLAMA_BASE_URL
}


class QuotaError(RuntimeError):
    """Rate limit still hit after every retry: usually the free tier's daily quota."""


class LLM:
    def __init__(self, provider=None, client=None, cache_dir=CACHE_DIR):
        load_dotenv(ROOT / ".env")
        self.provider = provider or os.getenv("LLM_PROVIDER", "groq")
        if self.provider not in PROVIDERS:
            raise ValueError(f"LLM_PROVIDER must be one of {list(PROVIDERS)}, "
                             f"not {self.provider!r}")
        base_url, key_var, model_var = PROVIDERS[self.provider]
        self.model = os.getenv(model_var)
        if not self.model:
            raise RuntimeError(f"Set {model_var} in .env (copy the model ID from the provider).")
        if self.provider == "ollama":
            base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/") + "/v1"
            api_key = "ollama"  # Ollama ignores the key, but the client needs a value
        else:
            api_key = os.getenv(key_var)
            if not api_key and client is None:  # a given client (tests, offline replay) needs none
                raise RuntimeError(f"Set {key_var} in .env (free key, no credit card).")
        self.client = client or openai.OpenAI(base_url=base_url, api_key=api_key,
                                              # local timeouts repeat at temperature 0
                                              max_retries=0 if self.provider == "ollama"
                                              else MAX_RETRIES,
                                              timeout=OLLAMA_TIMEOUT_S
                                              if self.provider == "ollama" else TIMEOUT_S)
        self.cache_dir = Path(cache_dir)
        # Ollama: "none" turns off a thinking model's long reasoning (qwen3 thinks for minutes
        # per step on a laptop GPU). Empty = the model's default. Part of the cache key.
        effort = os.getenv("OLLAMA_REASONING_EFFORT") if self.provider == "ollama" else None
        self.extra = {"reasoning_effort": effort} if effort else {}
        if self.provider == "ollama":
            self.extra["max_tokens"] = OLLAMA_MAX_TOKENS

    def chat(self, messages, tools=None, prompt_version="", tool_choice=None):
        """Send one chat request at temperature 0. Returns (message, usage, cached):
        the assistant message as a dict, token counts, and whether it came from the cache.
        tool_choice (e.g. one tool's name spec) forces that tool call."""
        request = {"model": self.model, "messages": messages, "temperature": 0}
        if tools:
            request["tools"] = tools
        if tool_choice:
            request["tool_choice"] = tool_choice
        request.update(self.extra)
        fingerprint = json.dumps({"provider": self.provider, "prompt_version": prompt_version,
                                  **request}, sort_keys=True, ensure_ascii=False)
        path = self.cache_dir / f"{hashlib.sha256(fingerprint.encode()).hexdigest()}.json"
        if path.exists():
            entry = json.loads(path.read_text(encoding="utf-8"))
            return entry["message"], entry["usage"], True

        try:
            response = self.client.chat.completions.create(**request)
        except openai.RateLimitError as e:
            raise QuotaError(f"{self.provider} still rate-limited after {MAX_RETRIES} retries "
                             "(daily free quota used up?). Wait, or switch LLM_PROVIDER in .env."
                             ) from e
        message = response.choices[0].message.model_dump(exclude_none=True)
        usage = {"prompt_tokens": response.usage.prompt_tokens,
                 "completion_tokens": response.usage.completion_tokens} if response.usage else {}

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"request": json.loads(fingerprint), "message": message,
                                    "usage": usage}, indent=1, ensure_ascii=False),
                        encoding="utf-8")
        return message, usage, False
