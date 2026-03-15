"""
Minimal OpenRouter client for LLM chat completions.
Uses OPENROUTER_API_KEY from environment.
"""
import json
import os
from typing import Any

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-4o-mini"  # cost-effective default


def chat(
    messages: list[dict[str, str]],
    *,
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
    temperature: float = 0.3,
) -> str:
    """
    Send messages to OpenRouter and return the assistant content string.
    Raises RuntimeError on HTTP or API errors.
    """
    key = api_key or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    try:
        import requests
    except ImportError:
        raise RuntimeError("Install requests: pip install requests") from None

    resp = requests.post(
        OPENROUTER_URL,
        headers=headers,
        data=json.dumps(payload),
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    choice = data.get("choices")
    if not choice:
        raise RuntimeError(f"OpenRouter response missing choices: {data}")
    content = choice[0].get("message", {}).get("content")
    if content is None:
        raise RuntimeError(f"OpenRouter response missing content: {choice[0]}")
    return content.strip()
