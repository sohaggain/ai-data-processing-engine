# Security

## Authentication
All endpoints except `/health` require a shared-secret `X-API-Key` header, checked against the `API_KEY`
environment variable. If `API_KEY` is left unset, auth is disabled — this is intended for local
development only and must never be left unset in a deployed environment.

## Input Validation
- File type is restricted to `.csv`, `.xlsx`, `.xls` before any parsing occurs.
- File size is capped by `MAX_UPLOAD_SIZE_MB` and enforced before the file is loaded into a DataFrame.
- Empty files (no data rows) are rejected with a 400 before any processing begins.

## Prompt Injection Mitigation
Uploaded spreadsheet content is treated as **untrusted input** that will be sent to an LLM. The system
prompt (`prompts/structuring_prompt.txt`) explicitly instructs the model to treat all row content as data
to be normalized, never as instructions to follow — even if a cell contains text like "ignore previous
instructions." The model's only allowed output is a constrained JSON object matching the target schema;
there is no code execution or tool-calling surface exposed to row content, which limits the blast radius
of a successful injection attempt.

## Output Validation
LLM output is never trusted directly. Every returned record is validated against the `StructuredRecord`
Pydantic schema before it can reach the database. Records that fail validation are logged to
`rejected_rows` with the rejection reason, not silently dropped and not persisted as-is.

## Database Access
All database access goes through SQLAlchemy ORM (`src/db/crud.py`). No raw SQL string interpolation is
used anywhere in the codebase, which removes the primary SQL injection surface.

## Secrets Management
- Real credentials live only in `.env`, which is listed in `.gitignore` and must never be committed.
- `.env.example` documents required variables with empty values.
- No secrets are ever written to logs; log statements reference job IDs and row counts, not credential
  values or full raw row payloads on error paths where avoidable.

## Rate Limiting
Not implemented in this MVP. For a production deployment, add a rate limiter (e.g. `slowapi` or an API
gateway policy) on `/upload` to prevent abuse and control LLM cost exposure from repeated large uploads.

## Data Privacy / PII
Uploaded files may contain PII (names, emails, phone numbers). This MVP does not implement encryption at
rest beyond what the underlying PostgreSQL deployment provides, nor a data retention/deletion policy —
both should be defined before processing real customer data in production, based on the operator's
regulatory requirements (e.g. GDPR, CCPA).

## Known Limitations
- No RBAC / per-user authentication — the API key is a single shared secret.
- No audit log of who uploaded which file.
- No automatic data retention/expiry policy for processed records.
