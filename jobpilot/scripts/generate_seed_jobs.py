"""Generate data/seed_jobs.jsonl: 1,000 SYNTHETIC job postings (deterministic, seed=42).

Everything here is invented: company names, descriptions, URLs (example.com). Each record has
`"source": "synthetic"` and each description ends with a disclaimer sentence.

    python -m scripts.generate_seed_jobs [--n 1000] [--out data/seed_jobs.jsonl]
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

ANCHOR = datetime(2026, 1, 15, tzinfo=UTC)
DISCLAIMER = "Note: this is a synthetic job posting generated for demo purposes."

LOCATIONS = [
    ("Remote (US)", 10), ("Remote (EU)", 7), ("Remote (Global)", 4), ("San Francisco, CA", 9),
    ("New York, NY", 9), ("Seattle, WA", 5), ("Austin, TX", 5), ("Toronto, Canada", 5),
    ("London, UK", 8), ("Berlin, Germany", 6), ("Amsterdam, Netherlands", 4),
    ("Dublin, Ireland", 3), ("Bangalore, India", 6), ("Singapore", 4), ("Sydney, Australia", 3),
]
SENIORITY = [("junior", 20), ("mid", 30), ("senior", 32), ("staff", 12), ("principal", 6)]
YEARS = {"junior": "0-2", "mid": "2-4", "senior": "5+", "staff": "8+", "principal": "10+"}
TITLE_PREFIX = {"junior": "Junior ", "mid": "", "senior": "Senior ", "staff": "Staff ",
                "principal": "Principal "}

ROLES: dict[str, dict] = {
    "backend": {
        "weight": 24,
        "titles": ["Backend Engineer", "Backend Software Engineer", "Platform Engineer",
                   "API Engineer"],
        "core": ["Python", "Go", "Java", "Node.js", "Rust", "Kotlin", "C#"],
        "mid": ["PostgreSQL", "Redis", "Kafka", "gRPC", "REST", "FastAPI", "Django",
                "Spring Boot", "RabbitMQ", "GraphQL"],
        "extra": ["Docker", "Kubernetes", "AWS", "GCP", "Terraform", "Microservices", "CI/CD",
                  "Observability", "MySQL", "DynamoDB"],
        "duties": [
            "Design and ship reliable {m1} services written in {c1} that serve millions of requests per day",
            "Own the data model and query performance of our {m2}-backed services",
            "Build and version public and internal APIs using {m3}",
            "Improve availability and on-call experience through better {x1} and alerting",
            "Review designs and code, and mentor engineers across the backend team",
            "Break a monolith into well-bounded services deployed with {x2}",
            "Reduce p99 latency and infrastructure cost across our core request path",
        ],
    },
    "frontend": {
        "weight": 18,
        "titles": ["Frontend Engineer", "Frontend Software Engineer", "UI Engineer",
                   "Web Engineer"],
        "core": ["TypeScript", "JavaScript", "React", "Vue", "Angular", "Svelte"],
        "mid": ["Next.js", "Redux", "GraphQL", "Tailwind CSS", "Webpack", "Vite", "React Query",
                "Storybook", "HTML/CSS"],
        "extra": ["Jest", "Cypress", "Playwright", "Accessibility", "Web Performance", "Figma",
                  "Design Systems", "Node.js", "CI/CD"],
        "duties": [
            "Build polished, accessible product surfaces in {c1} and {m1}",
            "Maintain our design system and component library documented in {m2}",
            "Drive web performance work: bundle size, Core Web Vitals and rendering strategy",
            "Partner with design and product to turn ambiguous ideas into shipped features",
            "Write unit and end-to-end tests with {x1} so releases stay boring",
            "Integrate with backend APIs via {m3} and improve client-side data fetching",
            "Raise the bar on frontend architecture, code review and mentoring",
        ],
    },
    "ml": {
        "weight": 20,
        "titles": ["Machine Learning Engineer", "ML Engineer", "Applied Scientist",
                   "AI Engineer", "NLP Engineer"],
        "core": ["Python", "PyTorch", "TensorFlow", "JAX"],
        "mid": ["Transformers", "LLMs", "RAG", "scikit-learn", "Hugging Face", "NLP",
                "Computer Vision", "Recommender Systems", "Fine-tuning", "Embeddings"],
        "extra": ["MLOps", "Kubernetes", "Docker", "AWS", "GCP", "Spark", "Airflow", "MLflow",
                  "SQL", "Vector Databases", "CUDA"],
        "duties": [
            "Train, evaluate and deploy models built with {c1} and {m1} into production",
            "Build retrieval and ranking pipelines using {m2} and measure them with offline metrics",
            "Design evaluation harnesses so we can tell whether a model change is a real improvement",
            "Productionise experiments with {x1} and keep inference latency and cost under control",
            "Collaborate with product to translate user problems into well-posed ML tasks",
            "Run A/B tests and analyse results to guide model roadmap decisions",
            "Own monitoring for data drift and model quality using {x2}",
        ],
    },
    "data": {
        "weight": 20,
        "titles": ["Data Engineer", "Analytics Engineer", "Data Scientist", "Data Platform Engineer",
                   "Data Analyst"],
        "core": ["Python", "SQL", "Scala", "R"],
        "mid": ["Spark", "dbt", "Airflow", "Snowflake", "BigQuery", "Kafka", "Redshift",
                "Databricks", "Pandas", "Looker"],
        "extra": ["AWS", "GCP", "Terraform", "Docker", "Data Modeling", "Great Expectations",
                  "Statistics", "Tableau", "Delta Lake", "CI/CD"],
        "duties": [
            "Build and operate batch and streaming pipelines on {m1} and {m2}",
            "Model trusted, well-documented datasets in {m3} for analysts and data scientists",
            "Own data quality: tests, lineage and SLAs for core tables using {x1}",
            "Write production-grade {c1} and {c2} for transformation and analysis",
            "Partner with stakeholders to define metrics and build self-serve dashboards",
            "Reduce warehouse cost and improve query performance",
            "Design experimentation and causal-inference analyses to inform product decisions",
        ],
    },
    "swe": {
        "weight": 18,
        "titles": ["Software Engineer", "Full-Stack Engineer", "Software Development Engineer",
                   "Product Engineer"],
        "core": ["Python", "TypeScript", "Java", "Go", "JavaScript", "C#", "Ruby"],
        "mid": ["React", "Node.js", "PostgreSQL", "Django", "Rails", "REST", "GraphQL",
                "Spring Boot", "Next.js"],
        "extra": ["Docker", "AWS", "GCP", "Kubernetes", "Redis", "CI/CD", "Terraform", "Jest",
                  "Microservices"],
        "duties": [
            "Ship end-to-end product features across the stack, from {m1} UIs to {m2} data layers",
            "Write clean, well-tested {c1} and keep our CI pipeline fast and trustworthy",
            "Own features from design doc through launch and iterate on customer feedback",
            "Improve developer experience, tooling and deployment with {x1}",
            "Participate in on-call and drive post-incident follow-ups",
            "Collaborate closely with product managers and designers on scope and tradeoffs",
            "Pick up well-scoped bugs and tech-debt items and raise the quality bar",
        ],
    },
}

GROUP_NAME = {"backend": "backend", "frontend": "frontend", "ml": "machine learning",
              "data": "data", "swe": "product"}

DOMAINS = [
    ("payments infrastructure for online marketplaces", "fintech"),
    ("a clinical-trial matching platform", "healthtech"),
    ("logistics software for regional freight carriers", "logistics"),
    ("developer tooling for observability", "devtools"),
    ("an online learning platform for working professionals", "edtech"),
    ("energy-grid forecasting software", "climate"),
    ("a B2B procurement marketplace", "marketplace"),
    ("cybersecurity analytics for mid-size enterprises", "security"),
    ("a consumer budgeting and savings app", "fintech"),
    ("collaboration software for creative teams", "saas"),
    ("computer-vision quality inspection for factories", "industrial"),
    ("travel booking and itinerary tools", "travel"),
    ("a telehealth scheduling and records platform", "healthtech"),
    ("real-estate analytics and valuation tools", "proptech"),
]
CO_A = ["Lumen", "Quanta", "Helix", "Verdant", "Cobalt", "Nimbus", "Aperture", "Tessera", "Meridian",
        "Halcyon", "Ironleaf", "Kestrel", "Orbital", "Pinecrest", "Redwood", "Stellar", "Tidewater",
        "Umbra", "Vantage", "Willow"]
CO_B = ["Systems", "Labs", "Works", "Analytics", "Cloud", "Health", "Robotics", "Pay", "Logistics",
        "Data", "AI", "Software", "Networks", "Energy"]
BENEFITS = [
    "Competitive salary and equity", "Flexible working hours", "Learning budget of $2,000 per year",
    "Generous parental leave", "Home-office stipend", "Private health coverage",
    "Quarterly team off-sites", "Four-day work weeks in summer",
]


def wchoice(rng: random.Random, pairs: list[tuple[str, int]]) -> str:
    return rng.choices([p[0] for p in pairs], weights=[p[1] for p in pairs], k=1)[0]


def make_companies(rng: random.Random, n: int = 90) -> list[tuple[str, tuple[str, str]]]:
    names: set[str] = set()
    while len(names) < n:
        names.add(f"{rng.choice(CO_A)} {rng.choice(CO_B)}")
    return [(c, rng.choice(DOMAINS)) for c in sorted(names)]


def make_job(rng: random.Random, job_id: int, companies) -> dict:
    role_key = rng.choices(list(ROLES), weights=[r["weight"] for r in ROLES.values()], k=1)[0]
    role = ROLES[role_key]
    seniority = wchoice(rng, SENIORITY)
    location = wchoice(rng, LOCATIONS)
    company, (product, _domain) = rng.choice(companies)
    title = TITLE_PREFIX[seniority] + rng.choice(role["titles"])

    core = rng.sample(role["core"], k=min(2, len(role["core"])))
    mid = rng.sample(role["mid"], k=3)
    extra = rng.sample(role["extra"], k=rng.randint(2, 4))
    skills = list(dict.fromkeys(core + mid + extra))
    fmt = {"c1": core[0], "c2": core[-1], "m1": mid[0], "m2": mid[1], "m3": mid[2],
           "x1": extra[0], "x2": extra[-1]}

    duties = [d.format(**fmt) for d in rng.sample(role["duties"], k=rng.randint(4, 5))]
    required = skills[: rng.randint(3, 5)]
    nice = [s for s in skills if s not in required][:3]
    years = YEARS[seniority]
    remote = location.startswith("Remote")
    article = "an" if title[0] in "AEIOU" or title.startswith(("ML", "NLP")) else "a"

    intro = (
        f"{company} is building {product}. We are a team of roughly {rng.choice([40, 80, 150, 300, 600])} "
        f"people and we are hiring {article} {title} to join our {GROUP_NAME[role_key]} "
        f"engineering group. {'This role is fully remote.' if remote else f'This role is based in {location} with a hybrid schedule.'}"
    )
    parts = [
        intro,
        "What you will do:\n" + "\n".join(f"- {d}." for d in duties),
        f"What we are looking for:\n- {years} years of professional experience in software or data work."
        f"\n- Hands-on experience with {', '.join(required[:-1])} and {required[-1]}."
        "\n- Clear written communication and a habit of testing and measuring your work.",
    ]
    if nice:
        parts.append(f"Nice to have: experience with {', '.join(nice)}.")
    parts.append("What we offer: " + "; ".join(rng.sample(BENEFITS, k=3)) + ".")
    parts.append(DISCLAIMER)

    posted = ANCHOR - timedelta(days=rng.randint(0, 89), hours=rng.randint(0, 23))
    return {
        "id": job_id,
        "title": title,
        "company": company,
        "location": location,
        "seniority": seniority,
        "description": "\n\n".join(parts),
        "skills": skills,
        "posted_at": posted.isoformat(),
        "url": f"https://jobs.example.com/synthetic/{job_id}",
        "source": "synthetic",
        "role_family": role_key,  # generator metadata; used later to label eval gold sets
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--out", default="data/seed_jobs.jsonl")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    companies = make_companies(rng)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for i in range(1, args.n + 1):
            f.write(json.dumps(make_job(rng, i, companies), ensure_ascii=False) + "\n")
    print(f"wrote {args.n} synthetic jobs -> {out}")


if __name__ == "__main__":
    main()
