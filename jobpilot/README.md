# JobPilot

LLM career agent + hybrid semantic job search + LLM evals. *(Work in progress — milestone M1 of 7.)*

All job data is **synthetic** (see `data/README.md`).

## Quickstart (M1)

```bash
cp .env.example .env
docker compose up --build        # Postgres 16 + pgvector, schema, 1,000 seed jobs, API on :8000
curl localhost:8000/health       # {"status":"ok","db":true,"jobs":1000}
```

Local dev without Docker for the app (DB still via compose):

```bash
docker compose up -d db
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m scripts.ingest         # creates schema + upserts data/seed_jobs.jsonl
uvicorn app.main:app --reload
ruff check . && pytest
```

Regenerate the seed data (deterministic): `python -m scripts.generate_seed_jobs`.
