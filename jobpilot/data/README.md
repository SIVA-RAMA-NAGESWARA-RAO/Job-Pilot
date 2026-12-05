# Data

**All data in this directory is synthetic.** Companies, people, job descriptions and URLs are
invented (URLs point to `jobs.example.com`). Any resemblance to real postings is coincidental.

- `seed_jobs.jsonl` — 1,000 postings, generated deterministically (seed 42) by
  `python -m scripts.generate_seed_jobs`. Fields: the `jobs` table columns plus `source`
  (`"synthetic"`) and `role_family` (generator metadata used to label eval gold sets in M5).
- `eval_queries.jsonl` — added in M5.
