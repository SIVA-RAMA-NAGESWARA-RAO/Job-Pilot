"""Pydantic v2 API schemas. Agent schemas (MatchResult, OutreachDraft, ...) arrive in M3."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobIn(BaseModel):
    """One line of data/seed_jobs.jsonl / body item of POST /ingest/jobs."""

    id: int | None = None
    title: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str
    seniority: str
    description: str = Field(min_length=1)
    skills: list[str] = Field(default_factory=list)
    posted_at: datetime
    url: str
    source: str = "synthetic"


class JobOut(JobIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class HealthOut(BaseModel):
    status: str
    db: bool
    jobs: int | None = None
