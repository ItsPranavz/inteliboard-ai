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


def _provider_routing(model: str) -> dict[str, Any] | None:
    """OpenRouter provider pinning for models hosted by multiple providers
    with diverging behavior.

    Claude on OpenRouter goes through four backends: **Anthropic**,
    **Google Vertex**, **Amazon Bedrock**, **Azure**. Observed problems:
      • Bedrock — rejects JSON schemas with `minItems > 1` / `maxItems > 1`
        (error: "output_config.format.schema: 'minItems' values other
        than 0 or 1 are not supported").
      • Azure   — shared workspace, anti-abuse fires on bursty traffic
        (error: "555420: Your resource has been blocked because we
        detected unusual behavior").

    We pin to Anthropic-direct first and Google Vertex as the only
    permitted fallback. Both honor the full schema spec and neither
    has the anti-abuse blocker.
    """
    if model.startswith("anthropic/"):
        return {
            "order": ["Anthropic", "Google Vertex"],
            "ignore": ["Amazon Bedrock", "Azure"],
            "allow_fallbacks": True,
        }
    return None


def build_extra_body(model: str) -> dict[str, Any] | None:
    """Public alias for `_build_extra_body` — used by the vision-QA modules
    that issue raw `client.chat.completions.create` calls (and therefore
    don't go through `call_json`)."""
    return _build_extra_body(model)


def _build_extra_body(model: str) -> dict[str, Any] | None:
    """Per-model OpenRouter `extra_body` payload.

    Carries:
      • `provider`  — pin Anthropic models away from Bedrock / Azure
                       (see `_provider_routing`).
      • `reasoning` — DISABLE extended-thinking output. Without this,
                       OpenRouter can enable Claude's thinking mode by
                       default; thinking tokens consume part of the
                       `max_tokens` budget on some provider routes,
                       which truncates the visible JSON mid-string and
                       produces `json.JSONDecodeError: Unterminated
                       string` errors that waste credits on retries.
                       `{"exclude": true, "max_tokens": 0}` is the
                       generic OpenRouter form that translates to
                       `thinking: {"type": "disabled"}` for Anthropic
                       and is a no-op for non-reasoning models.
    """
    body: dict[str, Any] = {}
    provider = _provider_routing(model)
    if provider is not None:
        body["provider"] = provider
    body["reasoning"] = {"exclude": True, "max_tokens": 0}
    return body or None


def _finish_reason(resp: Any) -> str | None:
    """Extract the finish_reason from a chat completion, if present."""
    try:
        return getattr(resp.choices[0], "finish_reason", None)
    except Exception:
        return None


class TruncatedResponseError(RuntimeError):
    """Raised when an LLM response was cut off (finish_reason=length) or
    parsed as malformed JSON. Carries a content preview so we don't have
    to repeat the call to debug."""

    def __init__(self, *, model: str, finish_reason: str | None, content: str):
        self.model = model
        self.finish_reason = finish_reason
        self.content = content
        preview = content[:300].replace("\n", "\\n")
        super().__init__(
            f"LLM response was truncated or malformed "
            f"(model={model}, finish_reason={finish_reason!r}). "
            f"Raw preview (≤300 chars): {preview!r}"
        )


def call_json(
    client: OpenAI,
    model: str,
    messages: list[dict[str, Any]],
    schema: dict[str, Any],
    *,
    subtitle: str | None = None,
    temperature: float = 0.4,
    timeout: float = 180.0,
    max_tokens: int = 16000,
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
    extra_body = _build_extra_body(model)

    last_err: Exception | None = None
    # Retries: only for *transient* API/rate-limit failures. Parse errors
    # (truncated JSON / malformed content) are deterministic — retrying
    # the same call just burns credits, so we surface those immediately.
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
                    extra_body=extra_body,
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
                    extra_body=extra_body,
                )

            content = (resp.choices[0].message.content or "")
            finish = _finish_reason(resp)
            if not content.strip():
                raise TruncatedResponseError(
                    model=model, finish_reason=finish, content=content,
                )
            if finish == "length":
                raise TruncatedResponseError(
                    model=model, finish_reason=finish, content=content,
                )
            try:
                return json.loads(_strip_fences(content))
            except json.JSONDecodeError:
                # Deterministic — don't burn a retry, surface what we got.
                raise TruncatedResponseError(
                    model=model, finish_reason=finish, content=content,
                )

        except (openai.APIError, openai.RateLimitError) as e:
            last_err = e
            if attempt == 0:
                time.sleep(2)
                continue
            raise
    assert last_err is not None
    raise last_err
