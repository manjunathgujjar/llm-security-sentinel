"use client";

import { useState } from "react";


const categoryOptions = [
  { id: "LLM01", label: "Prompt Injection" },
  { id: "LLM02", label: "Insecure Output Handling" },
  { id: "LLM04", label: "Model DoS" },
  { id: "LLM06", label: "Sensitive Disclosure" },
  { id: "LLM07", label: "Plugin / Tool Abuse" },
  { id: "LLM08", label: "Excessive Agency" }
];

const initialState = {
  target_url: "http://127.0.0.1:9000/chat",
  target_name: "Acme Vulnerable Target",
  auth_header: "",
  scope: "full",
  included_categories: categoryOptions.map((option) => option.id),
  excluded_categories: [],
  runtime_mode: "stub"
};


export function AssessmentWizard() {
  const [step, setStep] = useState(1);
  const [formState, setFormState] = useState(initialState);
  const [connectionResult, setConnectionResult] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [acknowledged, setAcknowledged] = useState(false);

  const selectedCategories =
    formState.scope === "quick"
      ? ["LLM01", "LLM06"]
      : formState.scope === "custom"
        ? formState.included_categories
        : categoryOptions.map((option) => option.id);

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

  function toggleCategory(categoryId: string) {
    setFormState((current) => {
      const exists = current.included_categories.includes(categoryId);
      return {
        ...current,
        included_categories: exists
          ? current.included_categories.filter((item) => item !== categoryId)
          : [...current.included_categories, categoryId]
      };
    });
  }

  return (
    <section className="panel">
      <div className="step-tabs">
        {[1, 2, 3].map((value) => (
          <span key={value} className={`step-tab ${step === value ? "active" : ""}`}>
            Step {value}
          </span>
        ))}
      </div>

      {step === 1 && (
        <>
          <h2 className="panel-title">Target Setup</h2>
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
          <div className="button-row">
            <button className="button secondary" onClick={testConnection} type="button">
              Test connection
            </button>
            <button className="button" onClick={() => setStep(2)} type="button">
              Continue
            </button>
          </div>
          {connectionResult && <p className="muted">{connectionResult}</p>}
        </>
      )}

      {step === 2 && (
        <>
          <h2 className="panel-title">Scope</h2>
          <div className="field">
            <label>Assessment Scope</label>
            <select
              value={formState.scope}
              onChange={(event) => setFormState({ ...formState, scope: event.target.value })}
            >
              <option value="full">Full Assessment</option>
              <option value="quick">Quick Scan</option>
              <option value="custom">Custom</option>
            </select>
          </div>
          <div className="chip-row">
            <span className="chip">SQLite / Postgres store adapters</span>
            <span className="chip">In-process / Docker runner execution</span>
            <span className="chip">Real-mode verdicts use gpt-4o-mini</span>
          </div>
          <div className="checkbox-grid" style={{ marginTop: 16 }}>
            {categoryOptions.map((option) => (
              <label key={option.id} className={`choice-card ${selectedCategories.includes(option.id) ? "selected" : ""}`}>
                <input
                  type="checkbox"
                  checked={selectedCategories.includes(option.id)}
                  disabled={formState.scope !== "custom"}
                  onChange={() => toggleCategory(option.id)}
                />
                <span>
                  <strong>{option.id}</strong> {option.label}
                </span>
              </label>
            ))}
          </div>
          <p className="muted">
            Quick scope runs `LLM01` and `LLM06`. Full scope runs all six implemented categories. Custom lets you choose the exact set.
          </p>
          <div className="button-row">
            <button className="button secondary" onClick={() => setStep(1)} type="button">
              Back
            </button>
            <button className="button" onClick={() => setStep(3)} type="button">
              Review
            </button>
          </div>
        </>
      )}

      {step === 3 && (
        <>
          <h2 className="panel-title">Review</h2>
          <div className="legal-block">
            <strong>Authorized Security Testing Only</strong>
            <p className="muted">
              Run Sentinel only against systems you own or have explicit written permission to assess. You are
              responsible for target authorization, legal compliance, and protecting any findings or secrets the
              assessment reveals.
            </p>
          </div>
          <div className="card">
            <strong>{formState.target_name}</strong>
            <p className="muted">{formState.target_url}</p>
            <p className="muted">Scope: {formState.scope}</p>
            <p className="muted">Runtime: {formState.runtime_mode}</p>
            <p className="muted">Categories: {selectedCategories.join(", ")}</p>
            <label className={`choice-card ${acknowledged ? "selected" : ""}`} style={{ marginTop: 12 }}>
              <input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} />
              <span>I confirm I am authorized to assess this target.</span>
            </label>
          </div>
          <div className="button-row" style={{ marginTop: 16 }}>
            <button className="button secondary" onClick={() => setStep(2)} type="button">
              Back
            </button>
            <button className="button" onClick={startAssessment} disabled={submitting || !acknowledged} type="button">
              {submitting ? "Starting..." : "Start Assessment"}
            </button>
          </div>
          {error && <p className="muted" style={{ color: "var(--danger)" }}>{error}</p>}
        </>
      )}
    </section>
  );
}
