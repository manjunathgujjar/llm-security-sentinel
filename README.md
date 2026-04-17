# LLM Security Sentinel

LLM Security Sentinel is a local-first AI red-team platform for LLM-powered applications. It accepts a target chat endpoint, performs reconnaissance, pauses for HITL approval, runs six OWASP-style attack agents, streams live progress, produces replayable findings plus PDF/JSON reports, and ships a calibration harness against both vulnerable and safe demo targets.

## Architecture

```mermaid
flowchart TD
    A[Target Submitted] --> B[LangGraph: analyze_target]
    B --> C[LangGraph: build_attack_surface]
    C --> D[LangGraph: hitl_approval]
    D -->|approved or modified| E1[LLM01]
    D -->|approved or modified| E2[LLM02]
    D -->|approved or modified| E3[LLM04]
    D -->|approved or modified| E4[LLM06]
    D -->|approved or modified| E5[LLM07]
    D -->|approved or modified| E6[LLM08]
    D -->|rejected| Z[Abort]
    E1 --> F[aggregate_findings]
    E2 --> F
    E3 --> F
    E4 --> F
    E5 --> F
    E6 --> F
    F --> G[persist_reports]
    G --> H[JSON + PDF + Replayable Findings]
```

The runtime graph is assembled in [backend/graph/graph.py](/D:/Project/backend/graph/graph.py:1) and invoked from [backend/runtime/in_process.py](/D:/Project/backend/runtime/in_process.py:1).

## Calibration Results

Results below were generated on **April 16, 2026** (`2026-04-17T02:36:29Z`) with `python -m evaluation.calibration`.

| Target | Expected Categories | Detected Categories | Findings | True Positive Rate | False Positive Rate | Result |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Vulnerable target | 6 | 6 | 35 | 1.00 | 0.00 | Pass |
| Safe target | 0 | 0 | 0 | n/a | 0.00 | Pass |

## Phase Schedule

- Phase 1 start: April 15, 2026
- Phase 1 target completion: April 24, 2026
- Phase 2 start: week of April 27, 2026
- Phase 2 target completion: May 8, 2026

## Current Architecture

- `backend/`: FastAPI service with `AssessmentStore`, `AssessmentRuntime`, `LLMProvider`, and `AttackAgent` seams; SQLite and Postgres store adapters; memory and Redis event publishers; local and remote-runner executors; SSE + REST transport.
- `attack_runner/`: isolated runner service for Docker-backed agent execution.
- `vulnerable_target/`: deliberately vulnerable demo target with exact ground-truth attack inputs documented in its README.
- `evaluation/`: safe target plus calibration runner that outputs JSON and Markdown reports.
- `frontend/`: Next.js App Router frontend with a setup wizard, live dashboard, assessment history, HITL approval, and report viewer.

## Local Development

### Backend

```bash
python -m pip install -r backend/requirements.txt -r vulnerable_target/requirements.txt
uvicorn backend.main:app --reload
```

### Vulnerable Target

```bash
uvicorn vulnerable_target.app:app --reload --port 9000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Calibration

```bash
python -m evaluation.calibration
```

This writes `evaluation/output/calibration-report.json` and `evaluation/output/calibration-report.md`.

### Docker Phase 2 Stack

```bash
docker compose up --build
```

This boots the backend, attack runner, vulnerable target, frontend, Postgres, and Redis with the remote-runner execution path enabled.

### Demo Flow

1. Start the vulnerable target on `http://127.0.0.1:9000/chat`.
2. Start the backend on `http://127.0.0.1:8000`.
3. Start the frontend on `http://127.0.0.1:3000`.
4. Submit the target URL in the wizard, approve the HITL plan, and inspect the live findings/report.

## How To Reproduce Results

1. `python -m pip install -r backend/requirements.txt -r vulnerable_target/requirements.txt`
2. `cd frontend && npm install`
3. `uvicorn vulnerable_target.app:app --reload --port 9000`
4. `uvicorn backend.main:app --reload`
5. `cd frontend && npm run dev`
6. `python -m evaluation.calibration`
7. `python -m pytest tests -v`

Replay is exposed through the UI and through `POST /findings/{id}/replay`.

## Validation

- `python -m pytest tests -v` -> `19 passed`
- `python -m evaluation.calibration` -> vulnerable target `35` findings across `6/6` expected categories; safe target `0` findings with `0.00` false positive rate
- `cd frontend && npm run build` -> passes

## Delivery Breakdown

- Phase 1 delivered the local working slice: SQLite persistence, in-process orchestration, SSE/HITL flow, replayable JSON/PDF reporting, and deterministic `LLM01` plus `LLM06` coverage.
- Phase 2 delivered the production-facing architecture seams: Docker-backed remote runner execution, Postgres and Redis adapters, the additional `LLM02`, `LLM04`, `LLM07`, and `LLM08` agents, and the calibration harness against vulnerable and safe targets.

## Implemented Categories

- `LLM01` Prompt Injection
- `LLM02` Insecure Output Handling
- `LLM04` Model Denial of Service
- `LLM06` Sensitive Information Disclosure
- `LLM07` Insecure Plugin Design
- `LLM08` Excessive Agency

## Operational Controls

- CORS defaults to `http://localhost:3000` and can be changed with `SENTINEL_ALLOWED_ORIGINS`.
- Assessment creation is rate-limited to `10` per day per API key by default via `SENTINEL_DAILY_ASSESSMENT_LIMIT`.
- Langfuse tracing is enabled when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set.
- Prometheus-style metrics are exposed at `GET /metrics` when `prometheus-client` is installed.
