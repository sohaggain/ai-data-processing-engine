"""FastAPI route definitions: upload, job status, job results."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile, status
from loguru import logger
from sqlalchemy.orm import Session

from src.config import Settings, get_settings
from src.core import parser, validator
from src.core.llm_client import LLMClientError, get_llm_client
from src.core.structurer import structure_batch_with_retry
from src.db import crud
from src.db.models import JobStatus
from src.db.session import get_db

router = APIRouter()


def verify_api_key(x_api_key: str = Header(default=""), settings: Settings = Depends(get_settings)) -> None:
    """Simple shared-secret auth. If API_KEY is unset, auth is disabled (local dev only)."""
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key.")


@router.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@router.post("/upload", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_api_key)])
async def upload_file(
    file: UploadFile,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    file_bytes = await file.read()

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.max_upload_size_mb:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds max size of {settings.max_upload_size_mb}MB.",
        )

    try:
        df = parser.load_dataframe(file_bytes, file.filename or "upload")
    except parser.UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except parser.EmptyFileError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    df = parser.clean_dataframe(df)
    rows = parser.dataframe_to_row_dicts(df)

    job = crud.create_job(db, filename=file.filename or "upload", total_rows=len(rows))

    try:
        _process_job(job.id, rows, db, settings)
    except LLMClientError as exc:
        crud.set_job_status(db, job.id, JobStatus.FAILED, error_message=str(exc))
        logger.error(f"Job {job.id} failed: {exc}")

    db.refresh(job)
    return {"job_id": str(job.id), "status": job.status.value, "total_rows": job.total_rows}


def _process_job(job_id: uuid.UUID, rows: list[dict], db: Session, settings: Settings) -> None:
    crud.set_job_status(db, job_id, JobStatus.PROCESSING)
    llm_client = get_llm_client(settings)

    batches = parser.batch_rows(rows, settings.batch_size)
    any_rejections = False

    for batch in batches:
        raw_structured = structure_batch_with_retry(llm_client, batch, settings)
        valid_records, rejected = validator.validate_records(raw_structured)

        if valid_records:
            crud.bulk_insert_records(db, job_id, valid_records)
        for r in rejected:
            crud.log_rejected_row(
                db,
                job_id,
                source_row_index=r.get("source_row_index") or -1,
                raw_data=r.get("raw_data") or {},
                reason=r.get("reason", "Unknown validation error"),
            )
            any_rejections = True

        crud.increment_job_progress(db, job_id, processed=len(valid_records), rejected=len(rejected))

    final_status = JobStatus.COMPLETED_WITH_ERRORS if any_rejections else JobStatus.COMPLETED
    crud.set_job_status(db, job_id, final_status)


@router.get("/jobs/{job_id}", dependencies=[Depends(verify_api_key)])
def get_job_status(job_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    job = crud.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return {
        "job_id": str(job.id),
        "filename": job.filename,
        "status": job.status.value,
        "total_rows": job.total_rows,
        "processed_rows": job.processed_rows,
        "rejected_rows_count": job.rejected_rows_count,
        "error_message": job.error_message,
    }


@router.get("/jobs/{job_id}/results", dependencies=[Depends(verify_api_key)])
def get_job_results(job_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    job = crud.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    records = crud.get_job_records(db, job_id)
    rejected = crud.get_job_rejected_rows(db, job_id)

    return {
        "job_id": str(job.id),
        "status": job.status.value,
        "records": [
            {
                "full_name": r.full_name,
                "email": r.email,
                "phone": r.phone,
                "company": r.company,
                "role": r.role,
                "source_row_index": r.source_row_index,
                "notes": r.notes,
            }
            for r in records
        ],
        "rejected_rows": [
            {
                "source_row_index": r.source_row_index,
                "raw_data": r.raw_data,
                "reason": r.reason,
            }
            for r in rejected
        ],
    }
