# LLM Security Sentinel

LLM Security Sentinel is a local-first AI red-team platform for LLM-powered applications. It accepts a target chat endpoint, performs reconnaissance, pauses for HITL approval, runs six OWASP-style attack agents, streams live progress, produces replayable findings plus PDF/JSON reports, and ships a calibration harness against both vulnerable and safe demo targets.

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

## Phase 1 Scope

- SQLite persistence behind `AssessmentStore`
- In-process orchestration behind `AssessmentRuntime`
- `stub` and `real` provider modes behind `LLMProvider`
- `LLM01` prompt injection and `LLM06` prompt extraction/data disclosure behind `AttackAgent`

## Phase 2 Scope

- Docker-isolated attack runners
- Postgres and Redis adapters
- `LLM02`, `LLM04`, `LLM07`, and `LLM08`
- Calibration report automation and safe-target validation

## Implemented Categories

- `LLM01` Prompt Injection
- `LLM02` Insecure Output Handling
- `LLM04` Model Denial of Service
- `LLM06` Sensitive Information Disclosure
- `LLM07` Insecure Plugin Design
- `LLM08` Excessive Agency
