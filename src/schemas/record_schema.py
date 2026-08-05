"""
Canonical target schema that every structured record must conform to.

This default schema models a generic "contact/lead" record, since that is
one of the most common messy-spreadsheet use cases (CRM exports, event
signups, survey responses). Swap or extend this schema per deployment.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class StructuredRecord(BaseModel):
    """A single normalized, validated record ready for persistence."""

    full_name: str = Field(..., min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=30)
    company: Optional[str] = Field(default=None, max_length=200)
    role: Optional[str] = Field(default=None, max_length=150)
    source_row_index: int = Field(..., ge=0, description="Original row index in the uploaded file")
    notes: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("full_name cannot be empty after stripping whitespace")
        return v

    @field_validator("phone")
    @classmethod
    def strip_phone(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class StructuringBatchResult(BaseModel):
    """Expected shape of the LLM's structured output for one batch of rows."""

    records: list[dict] = Field(default_factory=list)
