# Testing

## Test Levels

### Unit Tests (`tests/unit/`)
- `test_parser.py` — header normalization, deduplication, whitespace stripping, batching, unsupported/empty
  file rejection.
- `test_validator.py` — valid record acceptance, missing-required-field rejection, invalid email rejection,
  partial-success behavior across a mixed batch.

Run:
```bash
pytest tests/unit -v
```

### Integration Tests (`tests/integration/`)
- `test_upload.py` — exercises the `/upload` and `/health` endpoints end-to-end through FastAPI's
  `TestClient`, with the LLM client and database layer mocked so tests run without external dependencies
  or API costs.

Run:
```bash
pytest tests/integration -v
```

For full-fidelity integration testing against a real PostgreSQL instance, run the suite against the
`docker compose` stack rather than relying solely on mocks.

## AI Structuring Accuracy Evaluation
Maintain a small, fixed set of representative "messy" input rows (inconsistent column names, missing
fields, free-text notes) alongside their known-correct structured output ("golden" JSON). Periodically run
these through the live structuring pipeline and diff the output against the golden set to catch prompt or
model regressions before they reach production. This is a recommended operational practice, not yet wired
into automated CI (since it requires live LLM calls and cost).

## What Is NOT Yet Covered
- Load/performance testing under large files (thousands of rows)
- End-to-end tests against a live LLM provider (mocked in CI to avoid cost/flakiness)
- Multi-provider parity tests (Anthropic vs OpenAI vs Gemini output consistency)

These are documented as honest gaps rather than silently omitted — see README "Limitations."
