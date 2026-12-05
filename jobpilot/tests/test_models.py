from app.models import Base


def test_expected_tables_and_columns():
    t = Base.metadata.tables
    assert {"jobs", "candidates", "agent_runs", "eval_queries", "eval_results",
            "eval_runs"} <= set(t)
    assert {"id", "title", "company", "location", "seniority", "description", "skills",
            "posted_at", "url", "embedding", "search_tsv"} <= set(t["jobs"].c.keys())
    assert t["jobs"].c.embedding.type.dim == 1536
    assert {"candidate_id", "query", "tool_calls", "output_json", "latency_ms",
            "cost_usd", "created_at"} <= set(t["agent_runs"].c.keys())
    assert {"recall_at_10", "mrr", "ndcg_at_10", "json_valid", "grounded", "hallucinated",
            "latency_ms", "cost_usd"} <= set(t["eval_results"].c.keys())


def test_jobs_indexes():
    idx = {i.name: i for i in Base.metadata.tables["jobs"].indexes}
    assert idx["ix_jobs_embedding_hnsw"].dialect_options["postgresql"]["using"] == "hnsw"
    assert idx["ix_jobs_search_tsv"].dialect_options["postgresql"]["using"] == "gin"
