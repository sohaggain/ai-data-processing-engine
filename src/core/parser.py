"""
Deterministic parsing and cleaning of uploaded CSV/XLSX files using Pandas.

This layer intentionally handles everything that does NOT require semantic
understanding (type inference, whitespace, dedup, null handling) so that the
LLM is only invoked for genuinely ambiguous mapping/extraction work.
"""
from __future__ import annotations

import io

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


class UnsupportedFileTypeError(Exception):
    pass


class EmptyFileError(Exception):
    pass


def load_dataframe(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame based on its extension."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes))
    elif lower.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(file_bytes))
    else:
        raise UnsupportedFileTypeError(
            f"Unsupported file type for '{filename}'. Allowed: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    if df.empty:
        raise EmptyFileError(f"'{filename}' contains no data rows.")

    return df


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Apply deterministic cleaning: header normalization, dedup, null handling."""
    df = df.copy()

    # Normalize headers: strip whitespace, lowercase, collapse internal spaces
    df.columns = [str(c).strip().lower().replace("  ", " ") for c in df.columns]

    # Drop fully-empty rows/columns
    df = df.dropna(axis=0, how="all")
    df = df.dropna(axis=1, how="all")

    # Strip whitespace from all string cells
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()
        df[col] = df[col].replace({"nan": None, "": None, "None": None})

    # Drop exact duplicate rows
    df = df.drop_duplicates()

    # Reset index so it can be used as a stable source_row_index
    df = df.reset_index(drop=True)

    return df


def dataframe_to_row_dicts(df: pd.DataFrame) -> list[dict]:
    """Convert a cleaned DataFrame into a list of row dicts, each tagged with its source index."""
    rows = []
    for idx, row in df.iterrows():
        row_dict = row.to_dict()
        row_dict["_source_row_index"] = int(idx)
        rows.append(row_dict)
    return rows


def batch_rows(rows: list[dict], batch_size: int) -> list[list[dict]]:
    """Split rows into fixed-size batches for LLM structuring."""
    return [rows[i : i + batch_size] for i in range(0, len(rows), batch_size)]
