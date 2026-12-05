"""Engine/session factory and idempotent schema bootstrap."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models import Base

log = logging.getLogger(__name__)

engine = create_engine(get_settings().database_url, pool_pre_ping=True, pool_size=10)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

_TSV_TRIGGER_SQL = [
    """
    CREATE OR REPLACE FUNCTION jobs_tsv_update() RETURNS trigger AS $$
    BEGIN
      NEW.search_tsv :=
        setweight(to_tsvector('english', coalesce(NEW.title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(NEW.company, '') || ' ' ||
          coalesce(array_to_string(NEW.skills, ' '), '')), 'B') ||
        setweight(to_tsvector('english', coalesce(NEW.description, '')), 'C');
      RETURN NEW;
    END
    $$ LANGUAGE plpgsql
    """,
    "DROP TRIGGER IF EXISTS jobs_tsv_trigger ON jobs",
    """
    CREATE TRIGGER jobs_tsv_trigger
    BEFORE INSERT OR UPDATE OF title, company, skills, description ON jobs
    FOR EACH ROW EXECUTE FUNCTION jobs_tsv_update()
    """,
]


def get_session() -> Iterator[Session]:
    """FastAPI dependency."""
    with SessionLocal() as session:
        yield session


def wait_for_db(timeout_s: float = 60.0) -> None:
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError:
            if time.monotonic() > deadline:
                raise
            log.info("waiting for database...")
            time.sleep(1.0)


def init_db() -> None:
    """Create extension, tables, indexes and the tsvector trigger. Safe to call repeatedly."""
    wait_for_db()
    with engine.begin() as conn:
        # Serialise concurrent bootstraps (api + ingest container starting together).
        conn.execute(text("SELECT pg_advisory_xact_lock(727274)"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(conn)
        for stmt in _TSV_TRIGGER_SQL:
            conn.execute(text(stmt))
    log.info("database initialised")
