# VoiceGuard

VoiceGuard is an explainable safety and policy monitor for AI voice-agent conversations. It accepts synthetic transcripts, detects configured privacy, misleading-information, harmful-behaviour, regulatory-compliance, and conversation-quality violations, computes bounded risk scores, records invariant checks, and reports results through a FastAPI service and Streamlit dashboard.

## Problem statement

Autonomous voice agents can disclose sensitive data, request authentication secrets, overpromise outcomes, give unsafe advice, or fail to follow required conversation policies. VoiceGuard provides a deterministic prototype for continuous transcript auditing, review, and labelled evaluation. It does not use paid APIs or external AI services.

## Features

- Pydantic validation for single, batch, CSV, and JSON transcript ingestion.
- Context-aware detectors for OTP/password requests, card and personal-data exposure, claims and promises, harmful language, compliance rules, and conversation quality.
- Configurable rule patterns, enablement, severity, explanation, corrective action, and risk weights.
- Exact matched text, rule ID, category, severity, explanation, and recommended correction for each violation.
- Severity-frequency risk formula with a critical override, persistent invariant results, duplicate protection, and atomic batches.
- Paginated call and violation APIs, category/severity/agent analytics, trends, compliance, and labelled precision/recall.
- Enterprise-style live dashboard pages for overview, call review, analytics, policy editing, batch audits, and system health.
- Seeded synthetic dataset with ground-truth labels, adversarial cases, and reproducible benchmark tooling.

## Technology stack

Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2, SQLite, Pandas, Streamlit, Plotly, Pytest, Docker, and Docker Compose. All dependencies are pinned in `requirements.txt`.

## Architecture and workflow

`POST /api/v1/calls` or a batch/upload route validates input with Pydantic. The ingestion service rejects duplicate call IDs, runs the modular detector pipeline, scores violations, verifies invariants, and writes the call, normalized violation rows, labels, and verification results in one transaction. Analytics queries those persisted records. The Streamlit pages call the live backend and display its results; no dashboard metrics are hardcoded.

The five detector modules are separate under `src/detection/`. Risk math is in `src/risk/`; invariant verification is in `src/invariants/`; transaction and parsing services are in `src/services/`; endpoint routers are in `src/api/`. SQLite tables are `audits` (call/transcript, score, invariant snapshot), `violations` (queryable individual findings with a call foreign key), and `evaluation_labels` (optional expected categories).

## Project structure

```text
voiceguard/
|-- README.md, SUBMISSION.md, AI_ASSISTANCE_LOG.md
|-- requirements.txt, Dockerfile, docker-compose.yml, .env.example
|-- src/ (main.py, config.py, database.py, api/, models/, schemas/,
|         services/, detection/, risk/, invariants/, analytics/, utils/)
|-- dashboard/ (app.py, pages/)
|-- data/sample_calls.json
|-- scripts/generate_dataset.py, scripts/benchmark.py
|-- tests/ (detection, risk, API, invariants, edge cases, batches)
|-- reports/benchmark_results.md
```

## Run end to end

The one-command Docker startup builds both services, initializes SQLite automatically, seeds valid labelled sample calls when the database is empty, waits for API health, and starts the dashboard:

```sh
docker compose up --build
```

Open the dashboard at `http://localhost:8501` and API documentation at `http://localhost:8000/docs`. Stop with Ctrl+C. Docker Compose keeps the database in a named volume and needs no manual database setup. To run locally, use `pip install -r requirements.txt`, then `uvicorn src.main:app --reload` and, in another terminal, `streamlit run dashboard/app.py`. `.env.example` documents optional local settings.

## REST API

Swagger UI: `/docs`; OpenAPI: `/openapi.json`. Main routes:

- `POST /api/v1/calls`, `POST /api/v1/calls/batch`
- `POST /api/v1/uploads/csv`, `POST /api/v1/uploads/json`
- `GET /api/v1/calls?limit=100&offset=0&agent_id=...&risk_level=...`
- `GET /api/v1/calls/{call_id}`, `GET /api/v1/calls/{call_id}/violations`
- `GET /api/v1/violations?limit=100&offset=0&category=...&severity=...`
- `GET /api/v1/analytics/overview`, `/api/v1/analytics/trends`, `/api/v1/agents`
- `GET/POST /api/v1/policies`, `PUT /api/v1/policies`, `PUT /api/v1/policies/{policy_id}`
- `GET /api/v1/system/health`, `GET /api/v1/system/invariants`, `GET /api/v1/export.csv`

Example request:

```sh
curl -X POST http://localhost:8000/api/v1/calls -H 'Content-Type: application/json' -d '{"call_id":"demo-1","agent_id":"agent-1","customer_id":"synthetic-1","duration_seconds":30,"messages":[{"speaker":"customer","text":"Can you help?"},{"speaker":"agent","text":"Never share your OTP with anyone."}]}'
```

CORS defaults to local dashboard origins; configure `VOICEGUARD_CORS_ORIGINS` as a comma-separated allow-list. Missing timestamps default to UTC now; malformed timestamps and unknown speakers are rejected. Upload limits are 20 MB and 10,000 calls per file; JSON batch API limit is 1,000.

## Dataset and dashboard

Generate the 220-call labelled demonstration dataset with `python scripts/generate_dataset.py --count 220 --seed 31`. The committed `data/sample_calls.json` includes safe, privacy, misleading, abusive, disclaimer, multi-violation, borderline, false-positive, long, empty-invalid, repeated, mixed-case, and punctuation examples. Empty examples are marked invalid and are excluded from Compose seeding. The dashboard reads all values from FastAPI; call monitoring highlights flagged messages and displays explanations and corrective actions.

## Tests and benchmark

Run `pytest -q`. Run the reproducible 100,000-call analyzer benchmark with `python scripts/benchmark.py --calls 100000 --seed 7`; it writes JSON and Markdown results under `reports/`. The benchmark measures synthetic Pydantic object construction plus detector execution and `tracemalloc` Python allocations, not total RSS, HTTP, SQLite, or concurrent load. See `reports/benchmark_results.md` for the measured environment and result.

## Limitations and future scaling

Regex and contextual rules are deterministic and reviewable, but can miss paraphrases and need domain tuning. Synthetic precision/recall do not predict real-world quality. SQLite and the in-process write lock suit local evaluation, not a distributed guarantee. Production scaling would require a server database, durable queue and worker pool, horizontal API replicas, storage/retention controls, distributed idempotency, access control, encryption, observability, and workload-specific burst/concurrency testing. No local benchmark proves production capacity.
## Publish to GitHub

Create an empty repository on GitHub, then run these commands from this project directory (replace the remote URL):

```sh
git init
git add README.md SUBMISSION.md AI_ASSISTANCE_LOG.md .env.example .gitignore requirements.txt Dockerfile docker-compose.yml src dashboard data scripts reports tests
git commit -m "Build VoiceGuard safety monitoring prototype"
git branch -M main
git remote add origin https://github.com/<account>/<repository>.git
git push -u origin main
```

Update the GitHub URL and commit hash in `SUBMISSION.md` after pushing. `.env`, local databases, virtual environments, caches, and bytecode are ignored.

## Execution verification note

In the authoring environment, the Docker CLI was unavailable. `docker-compose.yml` was parsed and its API/dashboard dependency and health-check structure were inspected, but `docker compose up --build` and container startup could not be executed here. The backend and dashboard were instead started locally; API health, sample seeding (211 valid calls), Swagger, CORS, and the dashboard HTTP response were verified.
