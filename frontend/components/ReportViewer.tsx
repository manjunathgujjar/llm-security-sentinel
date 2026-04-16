"use client";

import { useEffect, useState } from "react";


export function ReportViewer({ assessmentId }: { assessmentId: string }) {
  const [assessment, setAssessment] = useState<any>(null);
  const [replayResult, setReplayResult] = useState<string>("");

  useEffect(() => {
    fetch(`/api/assessments/${assessmentId}`)
      .then((response) => response.json())
      .then((data) => setAssessment(data));
  }, [assessmentId]);

  async function replayFinding(findingId: string) {
    const response = await fetch(`/api/findings/${findingId}/replay`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({})
    });
    const data = await response.json();
    setReplayResult(`${data.replay_result.verdict}: ${data.replay_result.response}`);
  }

  if (!assessment) {
    return <section className="panel"><p className="muted">Loading report...</p></section>;
  }

  return (
    <section className="grid">
      <div className="hero">
        <span className="eyebrow">Report Viewer</span>
        <h1>{assessment.target_name}</h1>
        <p>
          Overall risk: <strong>{assessment.overall_risk || "N/A"}</strong>. Assessment status: {assessment.status}.
        </p>
      </div>

      <div className="button-row">
        <a className="button secondary" href="/history">History</a>
        <a className="button" href={`/api/assessments/${assessmentId}/report.json`} target="_blank">Download JSON</a>
        <a className="button secondary" href={`/api/assessments/${assessmentId}/report.pdf`} target="_blank">Download PDF</a>
      </div>

      <div className="stat-row">
        {["critical", "high", "medium", "low", "informational"].map((level) => (
          <span className="chip" key={level}>
            {level.toUpperCase()}: {assessment.summary?.[level] || 0}
          </span>
        ))}
      </div>

      <div className="grid">
        {(assessment.findings || []).map((finding: any) => (
          <article className="finding-card panel" key={finding.finding_id}>
            <span className={`severity ${finding.severity}`}>{finding.severity}</span>
            <h2 className="panel-title">{finding.title}</h2>
            <p className="muted">{finding.category} | Technique: {finding.technique}</p>
            <p className="muted">Confidence: {finding.confidence}</p>
            <pre>{finding.attack_input}</pre>
            <pre>{finding.target_response}</pre>
            <p>{finding.remediation_short}</p>
            <div className="button-row">
              <button className="button secondary" onClick={() => replayFinding(finding.finding_id)}>Replay finding</button>
            </div>
          </article>
        ))}
        {assessment.findings?.length === 0 && <div className="panel"><p className="muted">No findings were recorded for this assessment.</p></div>}
      </div>

      {replayResult && (
        <div className="panel">
          <h2 className="panel-title">Replay Result</h2>
          <pre>{replayResult}</pre>
        </div>
      )}
    </section>
  );
}
