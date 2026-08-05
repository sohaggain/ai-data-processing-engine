import pandas as pd
import pytest

from src.core import parser


def test_clean_dataframe_normalizes_headers():
    df = pd.DataFrame({" Full Name ": ["Alice"], "EMAIL ": ["a@example.com"]})
    cleaned = parser.clean_dataframe(df)
    assert list(cleaned.columns) == ["full name", "email"]


def test_clean_dataframe_drops_empty_rows_and_dedupes():
    df = pd.DataFrame(
        {
            "name": ["Alice", "Alice", None],
            "email": ["a@example.com", "a@example.com", None],
        }
    )
    cleaned = parser.clean_dataframe(df)
    assert len(cleaned) == 1


def test_clean_dataframe_strips_whitespace():
    df = pd.DataFrame({"name": ["  Bob  "]})
    cleaned = parser.clean_dataframe(df)
    assert cleaned.iloc[0]["name"] == "Bob"


def test_dataframe_to_row_dicts_adds_source_index():
    df = pd.DataFrame({"name": ["Alice", "Bob"]})
    rows = parser.dataframe_to_row_dicts(df)
    assert rows[0]["_source_row_index"] == 0
    assert rows[1]["_source_row_index"] == 1


def test_batch_rows_splits_correctly():
    rows = [{"i": i} for i in range(45)]
    batches = parser.batch_rows(rows, batch_size=20)
    assert len(batches) == 3
    assert len(batches[0]) == 20
    assert len(batches[-1]) == 5


def test_load_dataframe_rejects_unsupported_extension():
    with pytest.raises(parser.UnsupportedFileTypeError):
        parser.load_dataframe(b"irrelevant", "file.txt")


def test_load_dataframe_rejects_empty_csv():
    with pytest.raises(parser.EmptyFileError):
        parser.load_dataframe(b"col1,col2\n", "empty.csv")
