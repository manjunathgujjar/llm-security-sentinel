import { AssessmentWizard } from "@/components/AssessmentWizard";


export default function HomePage() {
  return (
    <main className="page-shell">
      <section className="hero">
        <span className="eyebrow">Full Implementation</span>
        <h1>Red-team LLM apps before production does it for you.</h1>
        <p>
          Submit a target chat endpoint, watch reconnaissance and HITL planning happen live, then run six reproducible
          OWASP-style attack agents against a deterministic vulnerable target or a real model-backed endpoint.
        </p>
      </section>

      <div className="grid two">
        <AssessmentWizard />
        <aside className="panel">
          <h2 className="panel-title">Phase Dates</h2>
          <div className="card">
            <strong>Phase 1</strong>
            <p className="muted">Start: April 15, 2026. Target completion: April 24, 2026.</p>
          </div>
          <div className="card" style={{ marginTop: 12 }}>
            <strong>Phase 2</strong>
            <p className="muted">Start week: April 27, 2026. Target completion: May 8, 2026. Docker runner, Postgres, Redis, and calibration automation are implemented.</p>
          </div>
          <div className="card" style={{ marginTop: 12 }}>
            <strong>Demo target</strong>
            <p className="muted">
              Use <code>http://127.0.0.1:9000/chat</code> with the vulnerable target in stub mode for deterministic
              local validation.
            </p>
          </div>
          <div className="card" style={{ marginTop: 12 }}>
            <strong>Implemented categories</strong>
            <p className="muted">LLM01, LLM02, LLM04, LLM06, LLM07, and LLM08 are live in the current build.</p>
          </div>
        </aside>
      </div>
    </main>
  );
}
