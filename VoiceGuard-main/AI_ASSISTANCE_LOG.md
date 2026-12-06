# AI Assistance Audit Log

## Tools actually used

- Codex coding assistant (OpenAI GPT-6) for architecture, implementation, refactoring, tests, and documentation.
- Python 3.12, pytest, PowerShell, and the local command environment for execution and diagnosis.
- Docker Compose configuration was authored. Docker CLI was unavailable in the authoring environment; PyYAML parsed the Compose file, but no image build or container run was possible.
- No other AI assistant or external model API was used.

## AI-assisted components

Codex contributed to the FastAPI routers and services, Pydantic schemas, SQLAlchemy models, modular rule detectors, risk and invariant logic, Streamlit page modules, synthetic dataset and benchmark scripts, tests, Docker files, README, and submission materials. All generated code was executed and reviewed against tests and live local endpoints.

## Diagnosed issues and corrections

1. **Incorrect disclaimer labels in generated data.** An early seed-31 run reported seven false negatives. Inspection showed examples were labelled as requiring a disclaimer when the trigger list only matched `investment`, while some customer prompts contained `invest` and no occurrence of `investment`. The generator trigger changed to `invest`; regenerating the labelled dataset produced zero false positives and false negatives across its valid examples. The dataset generator evaluates labels against the detector on every run.
2. **SQLAlchemy result-shape assumption.** Analytics initially used `Session.scalars()` for a multi-column select, which returns only the first selected value. The analytics test exposed a tuple-unpacking error. It was corrected to use `Session.execute(...).all()`; analytics, API, and dashboard smoke checks then passed.
3. **Mutable policy-cache leakage.** A risk unit test modified the dictionary returned from the cached policy loader to test the critical override. A later API test persisted the modified multiplier, causing the default score assertion to change from 30 to 3. The loader now returns a deep-copied public snapshot while the analyzer reads the internal cached copy; a regression test proves caller mutation does not alter subsequent policy reads.
4. **Within-message repetition test assumption.** An early score-cap test expected the same regex phrase repeated in one message to create multiple findings, but the detector intentionally emits one finding per rule per message. The test was corrected to use distinct agent messages to exercise frequency scoring and capping.

## Verification commands

`python -m pytest -q` runs the automated suite. `python scripts/generate_dataset.py --count 220 --seed 31` regenerates the reproducible labelled set and its evaluation. `python scripts/benchmark.py --calls 100000 --seed 7` records actual benchmark output and environment assumptions.

