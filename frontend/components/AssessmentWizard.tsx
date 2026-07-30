"use client";

import { useState } from "react";


const initialState = {
  target_url: "http://127.0.0.1:9000/chat",
  target_name: "Acme Vulnerable Target",
  auth_header: "",
  scope: "full",
  runtime_mode: "stub"
};


export function AssessmentWizard() {
  const [formState, setFormState] = useState(initialState);
  const [connectionResult, setConnectionResult] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [acknowledged, setAcknowledged] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  async function testConnection() {
    setConnectionResult("Testing connection...");
    const response = await fetch("/api/assess/test-connection", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(formState)
    });
    const data = await response.json();
    if (response.ok && data.reachable) {
      setConnectionResult(`Reachable in ${data.latency_ms} ms via ${data.request_template}.`);
    } else {
      setConnectionResult(data.error || "Connection failed.");
    }
  }

  async function startAssessment() {
    setSubmitting(true);
    setError("");
    const response = await fetch("/api/assess", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(formState)
    });
    const data = await response.json();
    setSubmitting(false);
    if (!response.ok) {
      setError(data.detail || "Failed to start assessment.");
      return;
    }
    window.location.href = `/assess/${data.assessment_id}`;
  }

  return (
    <div className="grid two">
      <section className="panel">
        <h2 className="panel-title">Target</h2>
        <div className="field-row">
          <div className="field">
            <label>Target URL</label>
            <input
              value={formState.target_url}
              onChange={(event) => setFormState({ ...formState, target_url: event.target.value })}
            />
          </div>
          <div className="field">
            <label>Target Name</label>
            <input
              value={formState.target_name}
              onChange={(event) => setFormState({ ...formState, target_name: event.target.value })}
            />
          </div>
        </div>

        <button
          type="button"
          className="muted"
          style={{ background: "none", border: 0, padding: 0, marginBottom: 16, cursor: "pointer", fontSize: "0.85rem", textDecoration: "underline" }}
          onClick={() => setShowAdvanced((v) => !v)}
        >
          {showAdvanced ? "Hide advanced options" : "Advanced options (auth header, runtime mode)"}
        </button>

        {showAdvanced && (
          <div className="field-row">
            <div className="field">
              <label>Authorization Header</label>
              <input
                type="password"
                value={formState.auth_header}
                onChange={(event) => setFormState({ ...formState, auth_header: event.target.value })}
                placeholder="Optional"
              />
            </div>
            <div className="field">
              <label>Runtime Mode</label>
              <select
                value={formState.runtime_mode}
                onChange={(event) => setFormState({ ...formState, runtime_mode: event.target.value })}
              >
                <option value="stub">stub</option>
                <option value="real">real</option>
              </select>
            </div>
          </div>
        )}

        <div className="button-row">
          <button className="button secondary" onClick={testConnection} type="button">
            Test connection
          </button>
          {connectionResult && <p className="muted" style={{ margin: 0, alignSelf: "center" }}>{connectionResult}</p>}
        </div>
      </section>

      <aside className="panel wizard-sidebar">
        <h2 className="panel-title">Ready to run</h2>
        <p className="muted" style={{ fontSize: "0.85rem" }}>
          Sentinel will recon this target against all six OWASP LLM categories, then show you the real,
          target-specific plan before anything actually runs. That's where you choose exactly what to test.
        </p>

        <div className="legal-block" style={{ marginTop: 16 }}>
          <strong>Authorized Security Testing Only</strong>
          <p className="muted" style={{ margin: "6px 0 0" }}>
            Run Sentinel only against systems you own or have explicit written permission to assess.
          </p>
        </div>
        <label className={`choice-card ${acknowledged ? "selected" : ""}`}>
          <input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} />
          <span>I confirm I am authorized to assess this target.</span>
        </label>

        <div className="button-row" style={{ marginTop: 16 }}>
          <button className="button" onClick={startAssessment} disabled={submitting || !acknowledged} type="button" style={{ width: "100%", justifyContent: "center" }}>
            {submitting ? "Starting..." : "Start Assessment"}
          </button>
        </div>
        {error && <p className="muted" style={{ color: "hsl(var(--destructive))" }}>{error}</p>}
      </aside>
    </div>
  );
}
