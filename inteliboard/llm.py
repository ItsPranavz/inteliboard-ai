"""OpenRouter client + code-gen call with prompt caching."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

from ._call import call_json
from .schema import MANIM_SCENE_SCHEMA

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
# Default code-gen model — DeepSeek v3.2. Real-world Manim runs with
# Claude Sonnet 4.6 cost ~$1.50/render with only a small quality bump
# vs. v3.2 (~$0.20/render). v3.2 supports json_schema, has no reasoning
# surcharge, and produces solid Manim. Repairs escalate to a smarter
# multimodal model (Claude Haiku 4.5) so we keep the smart model for the
# part of the loop where it matters most.
DEFAULT_MODEL = "deepseek/deepseek-v3.2"

# How many leading messages are static across calls (system + few-shot user
# + few-shot assistant). Their content gets a cache_control marker so
# OpenRouter / the provider can serve them from cache on subsequent calls.
_STATIC_PREFIX_LEN = 3


def make_client() -> OpenAI:
    """Build an OpenAI client pointed at OpenRouter, loading credentials from .env."""
    load_dotenv()
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Copy .env.example to .env and fill in your key."
        )
    return OpenAI(base_url=OPENROUTER_BASE_URL, api_key=api_key)


def resolve_model(explicit: str | None = None) -> str:
    """Pick the model to use: explicit arg > $INTELIBOARD_MODEL > DEFAULT_MODEL."""
    return explicit or os.environ.get("INTELIBOARD_MODEL") or DEFAULT_MODEL


def _mark_prefix_for_caching(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert the static prefix to structured-content form with a cache_control marker.

    Providers that honor cache_control (Anthropic, and increasingly others) will
    cache the prefix and bill it at a discount on subsequent calls within the
    cache TTL. Providers that ignore the annotation simply see plain text.
    """
    transformed: list[dict[str, Any]] = []
    for i, msg in enumerate(messages):
        if i >= _STATIC_PREFIX_LEN or isinstance(msg["content"], list):
            transformed.append(msg)
            continue
        block: dict[str, Any] = {"type": "text", "text": msg["content"]}
        # Mark the LAST static message as the cache breakpoint — everything up
        # to and including this block becomes the cached prefix.
        if i == _STATIC_PREFIX_LEN - 1:
            block["cache_control"] = {"type": "ephemeral"}
        transformed.append({"role": msg["role"], "content": [block]})
    return transformed


def generate_scene(
    client: OpenAI,
    model: str,
    messages: list[dict[str, Any]],
    *,
    temperature: float = 0.4,
    timeout: float = 180.0,
    max_tokens: int = 16000,
    enable_cache: bool = True,
) -> dict[str, str]:
    """Call the LLM with strict JSON schema enforcement.

    Returns `{scene_name, python_code, narration}`. Raises if any field is
    missing or the response can't be parsed.
    """
    payload = _mark_prefix_for_caching(messages) if enable_cache else messages
    data = call_json(
        client,
        model=model,
        messages=payload,
        schema=MANIM_SCENE_SCHEMA,
        temperature=temperature,
        timeout=timeout,
        max_tokens=max_tokens,
    )
    missing = [k for k in ("scene_name", "python_code") if k not in data]
    if missing:
        raise RuntimeError(f"LLM response missing required fields: {missing}")
    return data
