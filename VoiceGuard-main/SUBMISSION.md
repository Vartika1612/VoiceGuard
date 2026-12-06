**Submission Header:** Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Vartika Vashishtha  
**Institution & Roll Identifier:** VIT Bhopal University | [23BCE11137]  
**GitHub Repository Link:** https://github.com/Vartika1612/VoiceGuard/tree/main/VoiceGuard-main  
**Target Commit Hash:** 1b0cf6b99e38cba653dae96ae157ff3a68f13026

## Problem Definition

Voice agents may request authentication secrets, expose personal data, misrepresent products, make unsupported promises, give unsafe recommendations, or ignore required disclosures. VoiceGuard audits speaker-labelled transcripts and records explainable findings, risk, and invariant verification for human review.

## Solution Approach with Use Case

A call is validated with Pydantic, rejected if its call ID already exists, analyzed by category-specific configurable rules, assigned a severity-weighted risk score, invariant-checked, then stored atomically with its violations. Batch JSON, CSV, and file uploads use the same validation and audit pipeline. An operations reviewer searches calls and reviews highlighted statements and corrective actions in Streamlit.

Privacy checks distinguish an agent requesting an OTP/password from safe warnings, validate card numbers with Luhn, and normalize suspicious punctuation/spacing. Other modules detect misleading claims, harmful language, compliance-rule failures, repeated replies, and trailing unanswered questions. Each finding records its exact text, category, severity, rule, explanation, and recommended action.

## User Interface Design

The live Streamlit dashboard provides Overview, Call Monitoring, Violation Analytics, Policy Management, Batch Audit, and System Health pages. It reads backend APIs; it does not use static metrics. Start it at `http://localhost:8501` with Docker Compose.

## System Architecture & Technical Approach

FastAPI routers are separated under `src/api`; Pydantic schemas, SQLAlchemy models, ingestion/policy services, detectors, risk scoring, invariant verification, and analytics are separate packages. SQLite stores calls, queryable violation rows, and optional evaluation labels. Compose initializes the database and seeds valid examples from the synthetic dataset.

Default scoring is `min(100, 10 * sum(weight per violation))`, with weights LOW=1, MEDIUM=3, HIGH=6, CRITICAL=10. Frequency contributes linearly until capped. Any CRITICAL violation forces CRITICAL RISK and a score of at least 80. Bands are SAFE 0-19, LOW RISK 20-39, MEDIUM RISK 40-59, HIGH RISK 60-79, and CRITICAL RISK 80-100. Weights and multiplier are configurable.

## Invariants, Concurrency & Edge Conditions

The pipeline records checks for unique call IDs, valid violation references/enums, critical override, SAFE calls without findings, bounded scores, normalized timestamps, safety validation, and atomic/idempotent ingestion. A process-level write lock serializes local writes; database uniqueness remains the final duplicate guard. Tests cover malformed/null/empty inputs, unknown speakers, obfuscated secrets, failed transactions, large batches, and concurrent duplicate requests. Invalid batches roll back entirely.

## Empirical Benchmarks & Performance Metrics

The reproducible seed-7 run processed 100,000 synthetic two-message calls in **189.1299 s**, averaging **1.891299 ms/call** or **528.74 calls/s**, with **9,963 violations** and **0.16 MB Python-traced peak**. This is a local Python 3.12.10/Windows 11 analyzer benchmark; it includes Pydantic construction and detection, excludes HTTP/database/concurrency, and is not RSS. See `reports/benchmark_results.md`. The 220-example synthetic labelled set scores precision 1.0, recall 1.0, F1 1.0 on its own controlled examples only.

## Trade-Off Analysis & Scalability Limits

Rules favor deterministic, auditable behavior over broad semantic recall; contextual checks reduce but cannot eliminate false positives/negatives. SQLite and a process-local lock simplify reproducibility but do not establish production-scale capacity. Distributed deployment requires a server database, durable queues/workers, horizontally scaled APIs, distributed idempotency, protected transcript storage, retention controls, telemetry, security controls, and burst/concurrency load tests. Docker was unavailable in the execution environment, so Compose could be YAML-validated but not container-run.

## AI Assistance Audit Log

Codex (OpenAI GPT-6) assisted with code, tests, documentation, and refactoring; Python, pytest, PowerShell, and Docker configuration were used for development. The separate `AI_ASSISTANCE_LOG.md` records generated components and reproducible bugs, diagnoses, corrections, and test evidence. No other AI coding tool was used.


During seed-31 dataset generation, an initial ground-truth assumption labelled every investment prompt as requiring a disclaimer, while some prompts used `invest`; the evaluator reported seven false negatives. I changed the configured trigger to `invest`, regenerated the data, and added a deterministic test asserting zero synthetic false positives/negatives for that seed. This score applies only to this generated set. See `AI_ASSISTANCE_LOG.md` for further diagnosed issues and corrections.
