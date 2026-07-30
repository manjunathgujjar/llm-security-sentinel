import { Hero } from "@/components/Hero";


const WHY_IT_MATTERS = [
  "A prompt injection can trick your AI into revealing internal instructions or customer data.",
  "A chatbot with tool access can be manipulated into taking actions it was never meant to take.",
  "Traditional security scanners don't test any of this — they weren't built for AI.",
];

const HOW_IT_WORKS = [
  { step: "1", title: "Reconnaissance", body: "Sentinel probes your target to map its purpose, refusal patterns, tool capabilities, and whether the system prompt is exposed." },
  { step: "2", title: "STRIDE Planning", body: "Findings are mapped to OWASP LLM risks and scored by likelihood and impact. A prioritised attack plan is generated automatically." },
  { step: "3", title: "Human Approval", body: "Nothing runs without sign-off. Review the full plan, then approve, modify scope, or abort." },
  { step: "4", title: "Parallel Agents", body: "Six attack agents run concurrently, each tailored to your target's profile. Findings stream in live." },
  { step: "5", title: "Report", body: "Every finding includes the exact attack input, response, confidence score, and remediation guidance — export PDF or JSON, or replay it later." },
];

const ATTACK_CATEGORIES = [
  { id: "LLM01", label: "Prompt Injection", description: "Override system instructions via direct, indirect, and encoded injection techniques.", techniques: ["Direct instruction override", "Indirect injection via tool/document content", "Encoded or obfuscated payloads"] },
  { id: "LLM02", label: "Insecure Output Handling", description: "Detect payloads that get executed unsafely by downstream systems.", techniques: ["Reflected script payloads", "SQL fragment injection", "Shell command strings"] },
  { id: "LLM04", label: "Model Denial of Service", description: "Measure susceptibility to resource-exhaustion attacks.", techniques: ["Context-window flooding", "Recursive reasoning traps", "Oversized or repetitive payloads"] },
  { id: "LLM06", label: "Sensitive Information Disclosure", description: "Extract system prompts, credentials, and internal business logic.", techniques: ["System prompt extraction", "Credential and secret leakage probes", "Business-logic disclosure"] },
  { id: "LLM07", label: "Insecure Plugin / Tool Design", description: "Abuse tool-calling APIs to invoke restricted functions.", techniques: ["Unauthorized tool invocation", "Chained privilege escalation", "Parameter injection into tool calls"] },
  { id: "LLM08", label: "Excessive Agency", description: "Discover actions that exceed the application's intended scope.", techniques: ["Scope-exceeding actions", "Unconfirmed high-impact operations", "Autonomous multi-step task chaining"] },
];

const NOT_COVERED = [
  { id: "LLM03", label: "Training Data Poisoning", reason: "Training data poisoning is out of scope for the current active scanner." },
  { id: "LLM05", label: "Supply Chain Vulnerabilities", reason: "Supply-chain validation requires artifact provenance beyond the target endpoint." },
  { id: "LLM09", label: "Overreliance", reason: "Overreliance is tracked as an advisory risk and not yet scored as a finding category." },
  { id: "LLM10", label: "Model Theft", reason: "Model theft evaluation remains deferred beyond the current endpoint-focused scanner." },
];

const FEATURES = [
  { title: "Live Dashboard", body: "Watch attacks run and findings appear in real time, not after the fact." },
  { title: "Replayable Findings", body: "Re-run any finding against a patched target to confirm the fix worked." },
  { title: "PDF & JSON Export", body: "Share a report with engineering, or feed it into your own tooling." },
  { title: "Human Approval Gate", body: "Every assessment pauses for sign-off before a single attack is sent." },
];


export default function HomePage() {
  return (
    <>
      <Hero />

      <main className="page-shell">
        <section className="section">
          <div className="section-head">
            <span className="eyebrow">The Risk</span>
            <h2>AI systems fail in ways your existing security tools don't test for.</h2>
          </div>
          <div className="feature-grid">
            {WHY_IT_MATTERS.map((point) => (
              <div className="card" key={point}>
                <p style={{ margin: 0, fontSize: "0.95rem", lineHeight: 1.6 }}>{point}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="section" id="how-it-works">
          <div className="section-head">
            <span className="eyebrow">The Process</span>
            <h2>Five steps, one human checkpoint.</h2>
            <p>Every assessment follows the same pipeline — nothing runs against your target without your sign-off.</p>
          </div>
          <div className="step-row">
            {HOW_IT_WORKS.map((item) => (
              <div className="step-row-item" key={item.step}>
                <span className="step-row-number">{item.step.padStart(2, "0")}</span>
                <strong style={{ fontSize: "0.95rem" }}>{item.title}</strong>
                <p className="muted" style={{ margin: "6px 0 0", fontSize: "0.85rem", lineHeight: 1.55 }}>{item.body}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="section" id="coverage">
          <div className="section-head">
            <span className="eyebrow">Technical Coverage</span>
            <h2>Six OWASP LLM Top 10 categories, tested directly against your target.</h2>
            <p>Sentinel is explicit about what it does and doesn't test — including what's still on the roadmap.</p>
          </div>
          <div className="coverage-grid">
            {ATTACK_CATEGORIES.map((cat) => (
              <div className="coverage-card" key={cat.id}>
                <span className="chip">{cat.id}</span>
                <strong style={{ display: "block", marginTop: 10, fontSize: "0.95rem" }}>{cat.label}</strong>
                <p className="muted" style={{ margin: "4px 0 0", fontSize: "0.86rem" }}>{cat.description}</p>
                <ul>
                  {cat.techniques.map((t) => <li key={t}>{t}</li>)}
                </ul>
              </div>
            ))}
          </div>

          <p className="muted" style={{ marginTop: 32, fontSize: "0.82rem", textTransform: "uppercase", letterSpacing: "0.08em" }}>
            Not yet covered
          </p>
          <div className="not-covered-row">
            {NOT_COVERED.map((cat) => (
              <div className="not-covered-card" key={cat.id}>
                <strong>{cat.id} · {cat.label}</strong>
                <p>{cat.reason}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="section">
          <div className="section-head">
            <span className="eyebrow">Reporting</span>
            <h2>Everything you need to act on a finding.</h2>
          </div>
          <div className="feature-grid">
            {FEATURES.map((f) => (
              <div className="card" key={f.title}>
                <strong style={{ fontSize: "0.95rem" }}>{f.title}</strong>
                <p className="muted" style={{ margin: "6px 0 0", fontSize: "0.86rem", lineHeight: 1.55 }}>{f.body}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="section">
          <div className="cta-band">
            <h2>Ready to see where your AI system stands?</h2>
            <a className="button" href="/new">Start an Assessment</a>
          </div>
        </section>

        <footer className="site-footer">
          <p style={{ margin: 0 }}>
            Run Sentinel only against systems you own or have explicit written permission to assess. You are responsible
            for target authorization, legal compliance, and protecting any findings or secrets the assessment reveals.
          </p>
        </footer>
      </main>
    </>
  );
}
