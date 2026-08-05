"""FastAPI application entrypoint."""
from __future__ import annotations

import sys

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from loguru import logger

from src.api.routes import router
from src.config import get_settings

settings = get_settings()

logger.remove()
logger.add(sys.stdout, level=settings.log_level)

app = FastAPI(
    title="AI Data Processing Engine",
    description="Converts messy CSV/Excel uploads into validated, structured JSON persisted to PostgreSQL.",
    version="1.0.0",
)

app.include_router(router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):  # noqa: ANN001, ARG001
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})
