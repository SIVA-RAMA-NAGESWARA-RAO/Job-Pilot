import json
from collections import Counter
from pathlib import Path

from app.schemas import JobIn

SEED = Path(__file__).resolve().parents[1] / "data" / "seed_jobs.jsonl"


def load():
    return [json.loads(line) for line in SEED.read_text(encoding="utf-8").splitlines() if line]


def test_has_1000_unique_jobs():
    rows = load()
    assert len(rows) == 1000
    assert sorted(r["id"] for r in rows) == list(range(1, 1001))


def test_rows_validate_against_schema():
    for r in load():
        JobIn.model_validate(r)


def test_clearly_labelled_synthetic():
    for r in load():
        assert r["source"] == "synthetic"
        assert "synthetic" in r["description"].lower()
        assert "example.com" in r["url"]


def test_variety():
    rows = load()
    assert len(Counter(r["role_family"] for r in rows)) == 5
    assert len({r["location"] for r in rows}) >= 10
    assert len({r["seniority"] for r in rows}) == 5
    assert len({s for r in rows for s in r["skills"]}) >= 60
    assert all(len(r["skills"]) >= 6 for r in rows)
