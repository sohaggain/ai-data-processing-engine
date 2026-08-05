"""
Validates raw structured dicts (as returned by the LLM) against the
canonical Pydantic schema, separating valid records from rejected rows.
"""
from __future__ import annotations

from pydantic import ValidationError

from src.schemas.record_schema import StructuredRecord


def validate_records(raw_records: list[dict]) -> tuple[list[StructuredRecord], list[dict]]:
    """
    Returns (valid_records, rejected) where `rejected` is a list of dicts:
    {"source_row_index": int | None, "raw_data": dict, "reason": str}
    """
    valid: list[StructuredRecord] = []
    rejected: list[dict] = []

    for raw in raw_records:
        try:
            record = StructuredRecord(**raw)
            valid.append(record)
        except ValidationError as exc:
            rejected.append(
                {
                    "source_row_index": raw.get("source_row_index"),
                    "raw_data": raw,
                    "reason": str(exc),
                }
            )

    return valid, rejected
