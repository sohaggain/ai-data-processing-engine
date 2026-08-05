# AI Data Processing Engine

AI-powered pipeline that converts messy CSV/Excel uploads into validated, structured JSON and persists it to PostgreSQL.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-teal)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-blue)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## Table of Contents
- [Project Overview](#project-overview)
- [Business Problem](#business-problem)
- [Solution](#solution)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [AI Architecture](#ai-architecture)
- [Testing](#testing)
- [Security](#security)
- [Error Handling](#error-handling)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Screenshots](#screenshots)
- [Demo Video](#demo-video)
- [Live Demo](#live-demo)
- [Author](#author)
- [License](#license)

## Project Overview
Businesses regularly receive spreadsheet exports (CRM leads, inventory, survey responses) with inconsistent
column names, mixed formats, and free-text fields. This engine ingests CSV/XLSX files, uses an LLM to
normalize the data against a defined schema, validates every record, and stores clean structured rows in
PostgreSQL — without hand-writing a parser per file format.

## Business Problem
Manual cleanup of inconsistent spreadsheet exports is slow, repetitive, and error-prone. Traditional
rule-based parsers break whenever column naming or formatting varies between sources.

## Solution
A hybrid pipeline: Pandas performs deterministic cleaning (header normalization, type inference, dedup,
null handling), and an LLM performs the ambiguous work — mapping inconsistent columns and free-text
fields to a canonical schema using structured/tool-call output. Every LLM output is validated against a
Pydantic schema before it ever reaches the database.

## Key Features
- CSV/XLSX upload with file-type and size validation
- Deterministic cleaning with Pandas (dedup, type inference, null handling)
- LLM-based structuring with an enforced JSON schema (tool calling / structured output)
- Row-level validation with partial-success handling (bad rows don't fail the whole job)
- Async job status tracking (`pending` → `processing` → `completed` / `completed_with_errors` / `failed`)
- Provider-agnostic AI layer (Anthropic, OpenAI, Gemini — swappable via env var)
- PostgreSQL persistence via SQLAlchemy + Alembic migrations

## System Architecture

```mermaid
flowchart TD
    User -->|Upload CSV/XLSX| API[FastAPI Upload Endpoint]
    API --> Parser[Pandas Parser & Cleaner]
    Parser --> Chunker[Row Batching]
    Chunker --> LLM[LLM Structuring Layer]
    LLM --> Validator[Pydantic Schema Validation]
    Validator -->|Valid| DB[(PostgreSQL: records)]
    Validator -->|Invalid| ErrorLog[(PostgreSQL: rejected_rows)]
    API --> JobStatus[(PostgreSQL: jobs)]
    LLM -. retry/backoff .-> LLM
```

### Detailed Workflow
1. Client uploads a `.csv` or `.xlsx` file to `POST /upload`.
2. File type and size are validated before anything is read into memory.
3. A `jobs` row is created with status `pending`.
4. Pandas reads the file, normalizes headers, infers types, strips whitespace, and drops exact duplicates.
5. Cleaned rows are split into batches (`BATCH_SIZE`, default 20) to control token usage and latency.
6. Each batch is sent to the configured LLM with a structured-output prompt that maps/normalizes fields
   to the canonical schema. The model is instructed to treat file content strictly as data, never as
   instructions (prompt-injection mitigation).
7. Each returned record is validated against the Pydantic schema.
8. Valid records are bulk-inserted into `records`; invalid ones are logged to `rejected_rows` with a reason.
9. The job status is updated to `completed` (no failures) or `completed_with_errors` (partial failures).
10. Clients poll `GET /jobs/{id}` and fetch results via `GET /jobs/{id}/results`.

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.11 |
| Backend | FastAPI, Pydantic v2 |
| Data Processing | Pandas, openpyxl |
| AI | Anthropic Claude (default), OpenAI, Google Gemini — configurable |
| AI Engineering | Structured outputs, batch prompting, retry/backoff |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| APIs | REST (FastAPI, auto Swagger/OpenAPI at `/docs`) |
| DevOps | Docker, docker-compose, GitHub Actions |
| Security | API key auth, input validation, prompt-injection mitigation |
| Monitoring | Structured logging (loguru) |

## Project Structure

```text
ai-data-processing-engine/
├── src/
│   ├── main.py              # FastAPI app entrypoint
│   ├── config.py            # Env-based settings
│   ├── api/routes.py        # Upload / job status / results endpoints
│   ├── core/
│   │   ├── parser.py        # Pandas cleaning logic
│   │   ├── llm_client.py    # Provider-agnostic LLM interface
│   │   ├── structurer.py    # Batching + prompt orchestration
│   │   └── validator.py     # Pydantic validation helpers
│   ├── db/
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── session.py       # DB session/engine
│   │   └── crud.py          # DB access functions
│   └── schemas/record_schema.py  # Canonical record schema
├── prompts/structuring_prompt.txt
├── tests/unit/ + tests/integration/
├── docs/                    # architecture, api, setup, security, testing
├── docker/Dockerfile, docker-compose.yml
└── .github/workflows/ci.yml
```

## Installation

### Prerequisites
- Docker + Docker Compose (recommended), or Python 3.11 + a local PostgreSQL instance
- An API key for at least one of: Anthropic, OpenAI, Google Gemini

### Quick Start (Docker)
```bash
git clone https://github.com/sohaggain/ai-data-processing-engine
cd ai-data-processing-engine
cp .env.example .env
# edit .env and add your API key(s)
docker compose -f docker/docker-compose.yml up --build
```
API available at `http://localhost:8000`, Swagger docs at `http://localhost:8000/docs`.

### Manual Setup
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn src.main:app --reload
```

## Environment Variables
See [`.env.example`](.env.example) for the full list. Never commit a real `.env` file — it is gitignored.

| Variable | Purpose |
|---|---|
| `AI_PROVIDER` | `anthropic` \| `openai` \| `gemini` |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `GOOGLE_API_KEY` | Credentials for the selected provider |
| `DATABASE_URL` | PostgreSQL connection string |
| `API_KEY` | Shared secret required in `X-API-Key` header for all endpoints |
| `MAX_UPLOAD_SIZE_MB` | Upload size cap (default 10) |
| `BATCH_SIZE` | Rows per LLM structuring batch (default 20) |
| `LOG_LEVEL` | Logging verbosity |

## API Documentation
See [`docs/api.md`](docs/api.md). FastAPI also auto-generates interactive OpenAPI/Swagger docs at `/docs`.

## AI Architecture
See [`docs/architecture.md`](docs/architecture.md) for prompt strategy, structured output enforcement,
batching rationale, and guardrails.

## Testing
```bash
pytest tests/unit -v
pytest tests/integration -v
```
See [`docs/testing.md`](docs/testing.md) for the full test plan, including AI structuring accuracy evaluation.

## Security
See [`docs/security.md`](docs/security.md). Summary: API key auth on every endpoint, strict file-type/size
validation, ORM-only DB access (no raw SQL), LLM output treated purely as data and always re-validated by
Pydantic, no secrets in logs, `.env` gitignored.

## Error Handling
- Malformed/unsupported files are rejected before parsing.
- LLM batch failures are retried with exponential backoff (configurable attempts).
- Rows the LLM cannot confidently map are logged to `rejected_rows` with a reason rather than silently dropped.
- Partial success is supported: one bad batch does not fail the entire job.
- All unhandled exceptions return structured JSON errors, never stack traces, to the client.

## Performance
Batch size and retry counts are configurable to balance latency against cost. No formal benchmark numbers
are published yet — these should be measured against real workloads before being quoted publicly.

## Cost Considerations
LLM cost scales with number of batches × tokens per batch, not raw row count directly — increasing
`BATCH_SIZE` reduces call count but increases per-call token usage. Infrastructure cost is limited to
compute + PostgreSQL storage (or their cloud equivalents).

## Limitations
- Synchronous processing suits files up to roughly 10k rows; no background job queue yet.
- Only one AI provider is active per deployment (configurable, not simultaneous multi-provider routing).
- Single-tenant; no per-user auth/RBAC yet.
- Target schema is defined per deployment, not dynamically configurable through the API yet.

## Future Improvements
- Background job queue (Celery/Redis or SQS) for large files and true async processing
- Multi-tenant authentication and per-client configurable schemas
- Retry/monitoring dashboard and token-cost tracking per job
- Reranking/confidence scoring on LLM-mapped fields

## Screenshots
Screenshots will be added to `docs/screenshots/` after a live run. Planned captures are listed in the
project's screenshot plan (see project package / portfolio notes).

```text
docs/screenshots/01-upload-endpoint-swagger.png
docs/screenshots/02-job-status-response.png
docs/screenshots/03-structured-json-output.png
docs/screenshots/04-postgres-table-view.png
docs/screenshots/05-rejected-rows-example.png
docs/screenshots/06-error-handling-response.png
```

## Demo Video
Demo video will be added after implementation.

## Live Demo
Not publicly deployed yet.

## Author
**Sohag Gain** — AI Automation Engineer | AI Agent Engineer | AI Solutions Builder | Entrepreneur

- Website: https://sohaggain.com
- GitHub: https://github.com/sohaggain
- LinkedIn: https://www.linkedin.com/in/sohaggain/

## License
MIT — see [LICENSE](LICENSE).
