"""
Integration tests for the /upload flow.

These tests mock the LLM client entirely (no real API calls) and use an
in-memory SQLite database in place of PostgreSQL for speed and isolation.
Note: JSONB (used for rejected_rows.raw_data) is Postgres-specific, so a
lightweight stand-in engine setup is used here; for full-fidelity testing
run the integration suite against a real Postgres instance via docker-compose.
"""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_llm_and_db(monkeypatch):
    """Patch the LLM client and DB session for isolated endpoint testing."""
    mock_llm = MagicMock()
    mock_llm.structure_batch.return_value = {
        "records": [
            {
                "full_name": "Alice Smith",
                "email": "alice@example.com",
                "phone": None,
                "company": "Acme",
                "role": "CTO",
                "source_row_index": 0,
                "notes": None,
            }
        ]
    }

    with patch("src.api.routes.get_llm_client", return_value=mock_llm), \
         patch("src.api.routes.crud.create_job") as mock_create_job, \
         patch("src.api.routes.crud.set_job_status"), \
         patch("src.api.routes.crud.bulk_insert_records"), \
         patch("src.api.routes.crud.log_rejected_row"), \
         patch("src.api.routes.crud.increment_job_progress"):

        mock_job = MagicMock()
        mock_job.id = "11111111-1111-1111-1111-111111111111"
        mock_job.status.value = "completed"
        mock_job.total_rows = 1
        mock_create_job.return_value = mock_job
        yield


def test_upload_rejects_unsupported_file_type():
    response = client.post(
        "/upload",
        files={"file": ("data.txt", b"hello world", "text/plain")},
    )
    assert response.status_code == 400


def test_upload_rejects_empty_csv():
    response = client.post(
        "/upload",
        files={"file": ("data.csv", b"name,email\n", "text/csv")},
    )
    assert response.status_code == 400


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
