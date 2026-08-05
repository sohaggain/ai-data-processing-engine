"""
Provider-agnostic LLM client.

Exposes a single `structure_batch()` call so the rest of the codebase never
needs to know which provider (Anthropic / OpenAI / Gemini) is active. Only
the active provider's SDK needs to be installed/configured at runtime.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod

from loguru import logger

from src.config import Settings


class LLMClientError(Exception):
    pass


class BaseLLMClient(ABC):
    @abstractmethod
    def structure_batch(self, system_prompt: str, user_payload: str) -> dict:
        """Send a structuring request and return the parsed JSON response."""
        raise NotImplementedError


class AnthropicLLMClient(BaseLLMClient):
    def __init__(self, settings: Settings):
        import anthropic  # local import: only required if this provider is selected

        if not settings.anthropic_api_key:
            raise LLMClientError("ANTHROPIC_API_KEY is not set.")
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.ai_model

    def structure_batch(self, system_prompt: str, user_payload: str) -> dict:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_payload}],
        )
        text = "".join(block.text for block in response.content if getattr(block, "type", None) == "text")
        return _parse_json_response(text)


class OpenAILLMClient(BaseLLMClient):
    def __init__(self, settings: Settings):
        from openai import OpenAI  # local import: only required if this provider is selected

        if not settings.openai_api_key:
            raise LLMClientError("OPENAI_API_KEY is not set.")
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.ai_model or "gpt-4o"

    def structure_batch(self, system_prompt: str, user_payload: str) -> dict:
        response = self.client.chat.completions.create(
            model=self.model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
        )
        text = response.choices[0].message.content
        return _parse_json_response(text)


class GeminiLLMClient(BaseLLMClient):
    def __init__(self, settings: Settings):
        import google.generativeai as genai  # local import: only required if this provider is selected

        if not settings.google_api_key:
            raise LLMClientError("GOOGLE_API_KEY is not set.")
        genai.configure(api_key=settings.google_api_key)
        self.model = genai.GenerativeModel(settings.ai_model or "gemini-1.5-pro")

    def structure_batch(self, system_prompt: str, user_payload: str) -> dict:
        prompt = f"{system_prompt}\n\n{user_payload}"
        response = self.model.generate_content(
            prompt, generation_config={"response_mime_type": "application/json"}
        )
        return _parse_json_response(response.text)


def _parse_json_response(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        logger.error(f"LLM returned non-JSON output: {text[:500]}")
        raise LLMClientError(f"Failed to parse LLM JSON response: {exc}") from exc


def get_llm_client(settings: Settings) -> BaseLLMClient:
    """Factory that returns the configured provider's client."""
    if settings.ai_provider == "anthropic":
        return AnthropicLLMClient(settings)
    if settings.ai_provider == "openai":
        return OpenAILLMClient(settings)
    if settings.ai_provider == "gemini":
        return GeminiLLMClient(settings)
    raise LLMClientError(f"Unknown AI_PROVIDER: {settings.ai_provider}")
