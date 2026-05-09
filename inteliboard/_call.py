"""Single OpenRouter call helper used by every LLM step in the pipeline.

Centralizes:
  • attribution headers (HTTP-Referer / X-Title)
  • a 2-attempt retry on transient network / parsing errors
  • optional fallback from `json_schema` to free-form `json_object` for models
    that don't honor the strict-schema response format
  • code-fence stripping from the returned JSON

Callers pass already-built `messages` (so the cache_control marker for the
static prefix stays caller-controlled — see llm.py for that).
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import openai
from openai import OpenAI


_ATTRIBUTION_HEADERS_BASE = {
    "HTTP-Referer": "https://github.com/inteliboard-ai/inteliboard",
    "X-Title": "InteliBoard AI",
}


def _headers(subtitle: str | None) -> dict[str, str]:
    if not subtitle:
        return _ATTRIBUTION_HEADERS_BASE
    return {**_ATTRIBUTION_HEADERS_BASE, "X-Title": f"InteliBoard AI ({subtitle})"}


_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _strip_fences(text: str) -> str:
    return _FENCE_RE.sub("", text.strip())


def call_json(
    client: OpenAI,
    model: str,
    messages: list[dict[str, Any]],
    schema: dict[str, Any],
    *,
    subtitle: str | None = None,
    temperature: float = 0.4,
    timeout: float = 180.0,
    max_tokens: int = 8000,
    fallback_to_json_object: bool = False,
) -> dict[str, Any]:
    """Run a chat completion expecting a JSON object that matches `schema`.

    Retries once on transient errors (sleeps 2s in between). When
    `fallback_to_json_object=True`, if the strict json_schema format
    raises (some providers don't support it), falls back to
    `{"type": "json_object"}` and re-parses the result.

    Returns the parsed JSON dict.
    """
    headers = _headers(subtitle)
    strict_format = {"type": "json_schema", "json_schema": schema}

    last_err: Exception | None = None
    for attempt in range(2):
        try:
            try:
                resp = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    response_format=strict_format,
                    temperature=temperature,
                    timeout=timeout,
                    max_tokens=max_tokens,
                    extra_headers=headers,
                )
            except Exception:
                if not fallback_to_json_object:
                    raise
                resp = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    temperature=temperature,
                    timeout=timeout,
                    max_tokens=max_tokens,
                    extra_headers=headers,
                )

            content = (resp.choices[0].message.content or "")
            if not content.strip():
                raise RuntimeError("LLM returned empty content")
            return json.loads(_strip_fences(content))

        except (openai.APIError, openai.RateLimitError, json.JSONDecodeError) as e:
            last_err = e
            if attempt == 0:
                time.sleep(2)
                continue
            raise
    assert last_err is not None
    raise last_err
