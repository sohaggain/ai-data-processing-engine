"""
Orchestrates sending row batches to the LLM structuring layer, with retry
and backoff, and returns raw structured dicts for downstream validation.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from loguru import logger

from src.core.llm_client import BaseLLMClient, LLMClientError
from src.config import Settings

PROMPT_PATH = Path(__file__).resolve().parent.parent.parent / "prompts" / "structuring_prompt.txt"


def _load_system_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def structure_batch_with_retry(
    llm_client: BaseLLMClient,
    batch: list[dict],
    settings: Settings,
) -> list[dict]:
    """
    Send one batch of raw rows to the LLM and return the list of raw
    structured record dicts (pre-validation). Retries on transient failures.
    """
    system_prompt = _load_system_prompt()
    user_payload = json.dumps(batch, default=str)

    last_error: Exception | None = None
    for attempt in range(1, settings.max_llm_retries + 1):
        try:
            response = llm_client.structure_batch(system_prompt, user_payload)
            records = response.get("records", [])
            if not isinstance(records, list):
                raise LLMClientError("LLM response 'records' field is not a list.")
            return records
        except (LLMClientError, Exception) as exc:  # noqa: BLE001 - broad by design at the boundary
            last_error = exc
            logger.warning(f"LLM structuring attempt {attempt}/{settings.max_llm_retries} failed: {exc}")
            if attempt < settings.max_llm_retries:
                time.sleep(settings.llm_retry_backoff_seconds * attempt)

    logger.error(f"LLM structuring failed after {settings.max_llm_retries} attempts: {last_error}")
    raise LLMClientError(str(last_error)) from last_error
