"use client";

import { useEffect, useMemo, useState } from "react";


type ProgressEntry = {
  category: string;
  label: string;
  variant: number;
  total: number;
  findings_so_far: number;
};


export function LiveDashboard({ assessmentId }: { assessmentId: string }) {
  const [assessment, setAssessment] = useState<any>(null);
  const [status, setStatus] = useState("pending");
  const [events, setEvents] = useState<string[]>([]);
  const [progress, setProgress] = useState<Record<string, ProgressEntry>>({});
  const [findings, setFindings] = useState<any[]>([]);
  const [hitlPayload, setHitlPayload] = useState<any>(null);

  useEffect(() => {
    fetch(`/api/assessments/${assessmentId}`)
      .then((response) => response.json())
      .then((data) => {
        setAssessment(data);
        setStatus(data.status);
        setFindings(data.findings || []);
      });

    const source = new EventSource(`/api/assess/${assessmentId}/stream`);
    source.addEventListener("status_update", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setStatus(payload.status);
      setEvents((current) => [`[STATUS] ${payload.message}`, ...current].slice(0, 20));
    });
    source.addEventListener("hitl_request", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setHitlPayload(payload);
      setEvents((current) => [`[HITL] Review required for ${payload.target_name}`, ...current].slice(0, 20));
    });
    source.addEventListener("attack_progress", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setProgress((current) => ({ ...current, [payload.category]: payload }));
      setEvents((current) => [`[RUN] ${payload.category} variant ${payload.variant}/${payload.total}`, ...current].slice(0, 20));
    });
    source.addEventListener("finding_discovered", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setFindings((current) => [payload.finding, ...current]);
    });
    source.addEventListener("assessment_complete", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setEvents((current) => [`[DONE] Overall risk ${payload.overall_risk}`, ...current].slice(0, 20));
      setStatus("complete");
      fetch(`/api/assessments/${assessmentId}`)
        .then((response) => response.json())
        .then((data) => {
          setAssessment(data);
          setFindings(data.findings || []);
        });
    });
    source.addEventListener("error", () => {
      setEvents((current) => ["[ERROR] Stream disconnected.", ...current].slice(0, 20));
    });
    return () => source.close();
  }, [assessmentId]);

  async function sendDecision(action: "approve" | "reject") {
    await fetch(`/api/assess/${assessmentId}/hitl`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action })
    });
    if (action === "approve") {
      setHitlPayload(null);
    }
  }

  const summary = useMemo(() => {
    return findings.reduce(
      (accumulator, finding) => {
        const severity = finding.severity || "INFORMATIONAL";
        accumulator[severity] = (accumulator[severity] || 0) + 1;
        return accumulator;
      },
      {} as Record<string, number>
    );
  }, [findings]);

  return (
    <div className="grid two">
      <section className="panel">
        <span className="eyebrow">Assessment Dashboard</span>
        <h1 className="panel-title">{assessment?.target_name || assessmentId}</h1>
        <div className="status-banner">
          <strong>Status: {status}</strong>
          <span className="muted">{assessment?.target_url}</span>
        </div>
        {assessment?.attack_surface?.owasp_priorities?.length ? (
          <div className="chip-row" style={{ marginTop: 14 }}>
            {assessment.attack_surface.owasp_priorities.map((priority: any) => (
              <span className="chip" key={priority.category}>
                {priority.category} score {priority.priority_score}
              </span>
            ))}
          </div>
        ) : null}
        <div className="stat-row" style={{ marginTop: 14 }}>
          {["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"].map((level) => (
            <span className={`severity ${level}`} key={level}>
              {level}: {summary[level] || 0}
            </span>
          ))}
        </div>

        {hitlPayload && (
          <div className="card" style={{ marginTop: 18 }}>
            <h2 className="panel-title">Attack Plan Review Required</h2>
            <div className="progress-list" style={{ flexDirection: "column" as const, marginTop: 12 }}>
              {hitlPayload.categories?.map((category: any) => (
                <div key={category.category} className="card">
                  <strong>{category.category}</strong>
                  <div className="muted">{category.rationale}</div>
                  <div className="muted">{category.num_variants} variants planned</div>
                </div>
              ))}
            </div>
            <p className="muted">Estimated duration: {hitlPayload.estimated_duration_seconds}s</p>
            <div className="button-row">
              <button className="button" onClick={() => sendDecision("approve")}>Approve</button>
              <button className="button warn" onClick={() => sendDecision("reject")}>Abort</button>
            </div>
          </div>
        )}

        <div className="progress-list" style={{ flexDirection: "column" as const, marginTop: 18 }}>
          {Object.values(progress).map((entry) => (
            <div className="card" key={entry.category}>
              <strong>{entry.category} {entry.label}</strong>
              <div className="progress-bar" style={{ marginTop: 10 }}>
                <span style={{ width: `${(entry.variant / entry.total) * 100}%` }} />
              </div>
              <div className="muted" style={{ marginTop: 8 }}>
                {entry.variant}/{entry.total} variants, {entry.findings_so_far} findings
              </div>
            </div>
          ))}
        </div>

        {status === "complete" && (
          <div className="button-row" style={{ marginTop: 18 }}>
            <a className="button" href={`/reports/${assessmentId}`}>Open report</a>
            <a className="button secondary" href={`/api/assessments/${assessmentId}/report.json`} target="_blank">JSON</a>
            <a className="button secondary" href={`/api/assessments/${assessmentId}/report.pdf`} target="_blank">PDF</a>
          </div>
        )}
      </section>

      <aside className="panel">
        <h2 className="panel-title">Live Activity</h2>
        <div className="card">
          {events.length === 0 ? <p className="muted">Waiting for events...</p> : events.map((event) => <p key={event}>{event}</p>)}
        </div>

        <h2 className="panel-title" style={{ marginTop: 18 }}>Findings</h2>
        <div className="finding-list" style={{ flexDirection: "column" as const }}>
          {findings.map((finding) => (
            <div className="finding-card card" key={finding.finding_id}>
              <span className={`severity ${finding.severity}`}>{finding.severity}</span>
              <strong>{finding.title}</strong>
              <span className="muted">{finding.category}</span>
              <span className="muted">Confidence: {finding.confidence}</span>
              <pre>{finding.target_response}</pre>
            </div>
          ))}
          {findings.length === 0 && <p className="muted">No findings yet.</p>}
        </div>
      </aside>
    </div>
  );
}
