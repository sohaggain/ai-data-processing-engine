"""Database access functions (CRUD) — the only layer allowed to touch the ORM directly."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from src.db.models import Job, JobStatus, Record, RejectedRow
from src.schemas.record_schema import StructuredRecord


def create_job(db: Session, filename: str, total_rows: int) -> Job:
    job = Job(filename=filename, status=JobStatus.PENDING, total_rows=total_rows)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def set_job_status(db: Session, job_id: uuid.UUID, status: JobStatus, error_message: str | None = None) -> None:
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        return
    job.status = status
    if error_message:
        job.error_message = error_message
    db.commit()


def increment_job_progress(db: Session, job_id: uuid.UUID, processed: int, rejected: int) -> None:
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        return
    job.processed_rows = (job.processed_rows or 0) + processed
    job.rejected_rows_count = (job.rejected_rows_count or 0) + rejected
    db.commit()


def bulk_insert_records(db: Session, job_id: uuid.UUID, records: list[StructuredRecord]) -> None:
    orm_records = [
        Record(
            job_id=job_id,
            full_name=r.full_name,
            email=r.email,
            phone=r.phone,
            company=r.company,
            role=r.role,
            source_row_index=r.source_row_index,
            notes=r.notes,
        )
        for r in records
    ]
    db.bulk_save_objects(orm_records)
    db.commit()


def log_rejected_row(db: Session, job_id: uuid.UUID, source_row_index: int, raw_data: dict, reason: str) -> None:
    rejected = RejectedRow(job_id=job_id, source_row_index=source_row_index, raw_data=raw_data, reason=reason)
    db.add(rejected)
    db.commit()


def get_job(db: Session, job_id: uuid.UUID) -> Job | None:
    return db.query(Job).filter(Job.id == job_id).first()


def get_job_records(db: Session, job_id: uuid.UUID) -> list[Record]:
    return db.query(Record).filter(Record.job_id == job_id).all()


def get_job_rejected_rows(db: Session, job_id: uuid.UUID) -> list[RejectedRow]:
    return db.query(RejectedRow).filter(RejectedRow.job_id == job_id).all()
