"""Idempotently initialise the schema and upsert jobs from a JSONL file.

    python -m scripts.ingest [--path data/seed_jobs.jsonl] [--batch 200]

Embeddings are NOT computed here (see scripts/embed_jobs.py in M2). Re-ingesting a job whose
text changed clears its embedding so it gets re-embedded.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.db import SessionLocal, init_db
from app.models import Job
from app.schemas import JobIn

log = logging.getLogger("ingest")

JOB_COLUMNS = ("title", "company", "location", "seniority", "description", "skills",
               "posted_at", "url", "source")

# Text changed -> NULL the embedding so embed_jobs.py recomputes it; otherwise keep it.
_EMBEDDING_RESET = text(
    "CASE WHEN jobs.title <> excluded.title OR jobs.description <> excluded.description "
    "THEN NULL ELSE jobs.embedding END"
)


def read_jobs(path: Path) -> list[JobIn]:
    jobs: list[JobIn] = []
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            if line.strip():
                try:
                    jobs.append(JobIn.model_validate(json.loads(line)))
                except Exception as e:  # surface the offending line number
                    raise ValueError(f"{path}:{lineno}: {e}") from e
    return jobs


def upsert_jobs(jobs: list[JobIn], batch: int = 200) -> int:
    """Upsert by explicit id (seed data has ids 1..N). Returns number of rows written."""
    written = 0
    with SessionLocal() as session:
        for i in range(0, len(jobs), batch):
            chunk = jobs[i : i + batch]
            if any(j.id is None for j in chunk):
                raise ValueError("ingest requires explicit job ids; use POST /ingest/jobs instead")
            rows = [j.model_dump() for j in chunk]
            stmt = insert(Job).values(rows)
            set_ = {c: getattr(stmt.excluded, c) for c in JOB_COLUMNS}
            set_["embedding"] = _EMBEDDING_RESET
            session.execute(stmt.on_conflict_do_update(index_elements=[Job.id], set_=set_))
            written += len(rows)
        # Keep the serial sequence ahead of explicitly-inserted ids.
        session.execute(
            text("SELECT setval(pg_get_serial_sequence('jobs','id'), "
                 "(SELECT COALESCE(MAX(id), 1) FROM jobs))")
        )
        session.commit()
    return written


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="data/seed_jobs.jsonl")
    ap.add_argument("--batch", type=int, default=200)
    args = ap.parse_args()

    init_db()
    jobs = read_jobs(Path(args.path))
    n = upsert_jobs(jobs, args.batch)
    with SessionLocal() as s:
        total = s.scalar(select(func.count()).select_from(Job))
    log.info("ingested %d jobs from %s (table now has %s rows)", n, args.path, total)


if __name__ == "__main__":
    main()
