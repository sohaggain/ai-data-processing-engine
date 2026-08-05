from src.core import validator


def test_validate_records_accepts_valid_record():
    raw = [
        {
            "full_name": "Alice Smith",
            "email": "alice@example.com",
            "phone": "+1234567890",
            "company": "Acme",
            "role": "CTO",
            "source_row_index": 0,
            "notes": None,
        }
    ]
    valid, rejected = validator.validate_records(raw)
    assert len(valid) == 1
    assert len(rejected) == 0
    assert valid[0].full_name == "Alice Smith"


def test_validate_records_rejects_missing_required_field():
    raw = [{"email": "no-name@example.com", "source_row_index": 1}]
    valid, rejected = validator.validate_records(raw)
    assert len(valid) == 0
    assert len(rejected) == 1
    assert rejected[0]["source_row_index"] == 1


def test_validate_records_rejects_invalid_email():
    raw = [{"full_name": "Bob", "email": "not-an-email", "source_row_index": 2}]
    valid, rejected = validator.validate_records(raw)
    assert len(valid) == 0
    assert len(rejected) == 1


def test_validate_records_partial_success():
    raw = [
        {"full_name": "Alice", "source_row_index": 0},
        {"email": "no-name@example.com", "source_row_index": 1},  # missing full_name
    ]
    valid, rejected = validator.validate_records(raw)
    assert len(valid) == 1
    assert len(rejected) == 1
