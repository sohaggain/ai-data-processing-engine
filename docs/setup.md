# Setup Guide

## Prerequisites
- Docker + Docker Compose (recommended path), OR
- Python 3.11 and a local/remote PostgreSQL instance
- An API key for at least one LLM provider: Anthropic, OpenAI, or Google Gemini

## Option A — Docker (recommended)

```bash
git clone https://github.com/sohaggain/ai-data-processing-engine
cd ai-data-processing-engine
cp .env.example .env
# Edit .env: set AI_PROVIDER and the matching API key, set API_KEY for endpoint auth
docker compose -f docker/docker-compose.yml up --build
```

This starts PostgreSQL and the API. Swagger docs: `http://localhost:8000/docs`.

## Option B — Manual (local Python + Postgres)

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your DATABASE_URL pointing to a running PostgreSQL instance
```

Create the database schema (tables are created via SQLAlchemy metadata on first run in this MVP; for
production use, wire up Alembic migrations):

```bash
python -c "from src.db.session import engine; from src.db.models import Base; Base.metadata.create_all(engine)"
```

Run the API:
```bash
uvicorn src.main:app --reload
```

## Verifying the install
```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

## Running tests
```bash
pytest tests/unit -v
pytest tests/integration -v
```
