"use client";

import { useEffect, useMemo, useState } from "react";

import { FindingCard } from "@/components/FindingCard";


const OWASP_CATEGORIES = ["LLM01", "LLM02", "LLM04", "LLM06", "LLM07", "LLM08"];
const SEVERITY_LEVELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"] as const;
const RISK_COLORS: Record<string, string> = {
  CRITICAL: "hsl(0 84% 60% / 0.16)",
  HIGH: "hsl(32 90% 55% / 0.16)",
  MEDIUM: "hsl(48 85% 55% / 0.16)",
  LOW: "hsl(0 0% 60% / 0.14)",
  INFORMATIONAL: "hsl(0 0% 60% / 0.07)",
};

const RISK_BADGE_STYLE: Record<string, React.CSSProperties> = {
  CRITICAL: { background: "hsl(0 84% 60% / 0.14)", color: "hsl(0 84% 60%)", padding: "6px 16px", borderRadius: 999, fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.05rem" },
  HIGH:     { background: "hsl(32 90% 55% / 0.14)", color: "hsl(32 90% 55%)", padding: "6px 16px", borderRadius: 999, fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.05rem" },
  MEDIUM:   { background: "hsl(48 85% 55% / 0.14)", color: "hsl(48 85% 55%)", padding: "6px 16px", borderRadius: 999, fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.05rem" },
  LOW:      { background: "hsl(0 0% 60% / 0.16)", color: "hsl(0 0% 60%)", padding: "6px 16px", borderRadius: 999, fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.05rem" },
  INFORMATIONAL: { background: "hsl(0 0% 60% / 0.10)", color: "hsl(0 0% 60%)", padding: "6px 16px", borderRadius: 999, fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.05rem" },
};


export function ReportViewer({ assessmentId }: { assessmentId: string }) {
  const [assessment, setAssessment] = useState<any>(null);
  const [replayResult, setReplayResult] = useState<{ verdict: string; response: string } | null>(null);
  const [replayingId, setReplayingId] = useState<string | null>(null);

  useEffect(() => {
    fetch(`/api/assessments/${assessmentId}`)
      .then((response) => response.json())
      .then((data) => setAssessment(data));
  }, [assessmentId]);

  async function replayFinding(findingId: string) {
    setReplayingId(findingId);
    const response = await fetch(`/api/findings/${findingId}/replay`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({})
    });
    const data = await response.json();
    setReplayResult({ verdict: data.replay_result.verdict, response: data.replay_result.response });
    setReplayingId(null);
  }

  // Build risk heatmap: category → severity → count
  const heatmap = useMemo(() => {
    const map: Record<string, Record<string, number>> = {};
    for (const cat of OWASP_CATEGORIES) {
      map[cat] = {};
      for (const sev of SEVERITY_LEVELS) map[cat][sev] = 0;
    }
    for (const f of (assessment?.findings || [])) {
      const cat = f.category?.split(" ")[0] || ""; // "LLM01 - Prompt Injection" → "LLM01"
      const sev = f.severity as string;
      if (map[cat] && sev in map[cat]) map[cat][sev]++;
    }
    return map;
  }, [assessment]);

  const summary = useMemo(() => {
    const counts: Record<string, number> = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0, INFORMATIONAL: 0 };
    for (const f of (assessment?.findings || [])) {
      const s = f.severity as string;
      if (s in counts) counts[s]++;
    }
    return counts;
  }, [assessment]);

  const totalFindings = (assessment?.findings || []).length;

  if (!assessment) {
    return (
      <section className="panel" style={{ minHeight: 200, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <p className="muted">Loading report…</p>
      </section>
    );
  }

  return (
    <section className="grid">
      {/* Hero */}
      <div className="hero">
        <span className="eyebrow">Security Report</span>
        <h1>{assessment.target_name}</h1>
        <p className="muted">{assessment.target_url} · {assessment.status}</p>
      </div>

      {/* Action bar */}
      <div className="button-row">
        <a className="button secondary" href="/history">← History</a>
        <a className="button" href={`/api/assessments/${assessmentId}/report.json`} target="_blank">Download JSON</a>
        <a className="button secondary" href={`/api/assessments/${assessmentId}/report.pdf`} target="_blank">Download PDF</a>
      </div>

      {/* Executive summary */}
      <div className="panel">
        <span className="eyebrow">Executive Summary</span>
        <div style={{ display: "flex", alignItems: "center", gap: 20, marginTop: 16, flexWrap: "wrap" }}>
          <div>
            <p className="muted" style={{ margin: 0, fontSize: "0.8rem", textTransform: "uppercase", letterSpacing: "0.07em" }}>Overall risk</p>
            <span style={RISK_BADGE_STYLE[assessment.overall_risk || "INFORMATIONAL"]}>
              {assessment.overall_risk || "INFORMATIONAL"}
            </span>
          </div>
          <div style={{ flex: 1, minWidth: 200 }}>
            <p className="muted" style={{ margin: "0 0 8px", fontSize: "0.8rem" }}>
              {totalFindings} finding{totalFindings !== 1 ? "s" : ""} discovered across {OWASP_CATEGORIES.length} OWASP LLM categories.
              {summary.CRITICAL > 0 && ` ${summary.CRITICAL} critical issue${summary.CRITICAL > 1 ? "s" : ""} require immediate remediation.`}
              {summary.CRITICAL === 0 && summary.HIGH > 0 && ` ${summary.HIGH} high-severity issue${summary.HIGH > 1 ? "s" : ""} should be prioritised.`}
              {summary.CRITICAL === 0 && summary.HIGH === 0 && " No critical or high-severity findings were detected."}
            </p>
            <div className="stat-row">
              {SEVERITY_LEVELS.map((level) => (
                <span className={`severity ${level}`} key={level}>{level}: {summary[level]}</span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Risk heatmap */}
      <div className="panel">
        <span className="eyebrow">Risk Heatmap</span>
        <p className="muted" style={{ margin: "6px 0 14px", fontSize: "0.88rem" }}>Findings by OWASP category and severity</p>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.88rem" }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: "6px 10px", color: "hsl(var(--muted-foreground))", fontWeight: 600 }}>Category</th>
                {SEVERITY_LEVELS.map((sev) => (
                  <th key={sev} style={{ textAlign: "center", padding: "6px 10px", color: "hsl(var(--muted-foreground))", fontWeight: 600, minWidth: 80 }}>{sev}</th>
                ))}
                <th style={{ textAlign: "center", padding: "6px 10px", color: "hsl(var(--muted-foreground))", fontWeight: 600 }}>Total</th>
              </tr>
            </thead>
            <tbody>
              {OWASP_CATEGORIES.map((cat) => {
                const row = heatmap[cat];
                const rowTotal = Object.values(row).reduce((a, b) => a + b, 0);
                return (
                  <tr key={cat}>
                    <td style={{ padding: "8px 10px", fontWeight: 600 }}>{cat}</td>
                    {SEVERITY_LEVELS.map((sev) => (
                      <td key={sev} style={{
                        textAlign: "center",
                        padding: "8px 10px",
                        background: row[sev] > 0 ? RISK_COLORS[sev] : "transparent",
                        fontWeight: row[sev] > 0 ? 700 : 400,
                        color: row[sev] > 0 ? "hsl(var(--foreground))" : "hsl(var(--muted-foreground))",
                        borderRadius: 8,
                      }}>
                        {row[sev] || "—"}
                      </td>
                    ))}
                    <td style={{ textAlign: "center", padding: "8px 10px", fontWeight: 700, color: rowTotal > 0 ? "hsl(var(--foreground))" : "hsl(var(--muted-foreground))" }}>
                      {rowTotal || "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Findings */}
      <div>
        <h2 className="panel-title" style={{ marginBottom: 14 }}>
          Findings <span className="muted" style={{ fontWeight: 400, fontSize: "0.85rem" }}>({totalFindings})</span>
        </h2>
        <div className="grid">
          {(assessment.findings || []).map((finding: any) => (
            <FindingCard
              finding={finding}
              key={finding.finding_id}
              onReplay={replayFinding}
              replayingId={replayingId}
            />
          ))}
          {totalFindings === 0 && (
            <div className="panel"><p className="muted">No findings were recorded for this assessment.</p></div>
          )}
        </div>
      </div>

      {/* Replay result */}
      {replayResult && (
        <div className="panel">
          <h2 className="panel-title">Replay Result</h2>
          <span className={`severity ${replayResult.verdict === "FIXED" ? "LOW" : "CRITICAL"}`} style={{ marginBottom: 10, display: "inline-flex" }}>
            {replayResult.verdict}
          </span>
          <pre style={{ marginTop: 10 }}>{replayResult.response}</pre>
          <button className="button secondary" style={{ marginTop: 12 }} onClick={() => setReplayResult(null)}>Dismiss</button>
        </div>
      )}
    </section>
  );
}
