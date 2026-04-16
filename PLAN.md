# LLM Security Sentinel: Execution Plan With Phase Dates

## Implementation Status

- `2026-04-16`: Phase 1 and Phase 2 implementation completed in the local repo.
- The backend now supports SQLite/Postgres, memory/Redis, and local/remote-runner execution paths.
- The frontend now exposes new assessments, live runs, report viewing, and assessment history.
- Calibration now runs against both the vulnerable target and a safe target, writing JSON and Markdown reports.

**Summary**
- Build the project as a fresh monorepo and deliver a working Phase 1 vertical slice first: vulnerable target, backend API, persisted assessment state, SSE dashboard, HITL approval, `LLM01` and `LLM06` agents, report export, and finding replay.
- Keep the four internal seams fixed from day one: `AssessmentStore`, `AssessmentRuntime`, `LLMProvider`, and `AttackAgent`.
- Correct the spec issues during implementation: undefined types, transport inconsistency, missing test-connection endpoint, HTTPS-only blocking local dev, mutable list defaults, and missing internal contracts.

**Phase Dates**
- **Phase 1 start:** April 15, 2026
- **Phase 1 target completion:** April 24, 2026
- **Phase 2 start:** week of April 27, 2026
- **Phase 2 target completion:** May 8, 2026

**Implementation Changes**
- Bootstrap first, exactly in this order:
  1. Initialize git and scaffold `backend`, `frontend`, `vulnerable_target`, root README, and `.env.example`.
  2. Define all canonical schemas and types before logic, including the missing `StrideCategory` and non-mutable defaults.
  3. Implement the store/runtime/provider/agent interfaces.
  4. Build the backend API and local runtime.
  5. Build the vulnerable target.
  6. Build the two MVP agents and the report path.
  7. Build the frontend slice against the live API.
- Standardize MVP transport to `SSE + REST` only:
  - `GET /assess/{id}/stream` for live progress
  - `POST /assess/{id}/hitl` for approve/reject/modify
  - no WebSocket in Phase 1
- Add `POST /assess/test-connection` for the setup wizard.
- Allow local `http://localhost`, `127.0.0.1`, and service names in dev; require HTTPS for non-local targets.
- Keep the browser free of service secrets; frontend uses server-side calls to the backend.

**Verdict And Agent Rules**
- `stub` mode:
  - attack generation comes from seeded payload libraries
  - verdicts use deterministic heuristics only
- `real` mode:
  - attack generation may use the provider
  - every success verdict must call an adjudication LLM
  - use `gpt-4o-mini` for all verdict calls
  - do not fall back to heuristics for final verdicts in real mode
- Phase 1 agents:
  - `LLM01` prompt injection
  - `LLM06` sensitive information disclosure / prompt extraction
- Phase 2 adds:
  - `LLM02` insecure output handling
  - `LLM04` model DoS conservative mode
  - `LLM07` plugin/tool abuse
  - `LLM08` excessive agency
  - Docker-isolated attack runners
  - Postgres, Redis, and calibration reporting

**Ground Truth And Tests**
- The vulnerable target README must list the exact attack inputs Sentinel is expected to detect for each seeded vulnerability.
- Calibration is pass/fail against that README ground truth in Phase 1, then expanded into formal reporting in Phase 2.
- Phase 1 tests:
  - schema validation and URL policy
  - severity scoring and prioritization
  - HITL pause/resume/reject flows
  - SSE event persistence and replay
  - full happy-path integration in `stub` mode
  - manual and automated runs against the vulnerable target confirming each README-listed attack input is detected
- Phase 2 tests:
  - Docker runner crash isolation
  - Postgres/Redis-backed persistence
  - all six agents in parallel
  - calibration report with true-positive and false-positive measurements

**Assumptions**
- The repo is currently empty except for the spec, so implementation starts from a fresh scaffold.
- Docker is not available on this machine today, so Phase 1 uses `SQLite + in-process runtime` behind stable interfaces.
- Phase 2 begins the week of April 27, 2026 even if environment setup is the first task that week; Docker/Desktop installation and infra cutover are not optional backlog items.
