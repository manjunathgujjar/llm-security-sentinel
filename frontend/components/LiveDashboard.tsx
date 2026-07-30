"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { FindingCard } from "@/components/FindingCard";
import { HITLPanel } from "@/components/HITLPanel";


type ProgressEntry = {
  category: string;
  label: string;
  variant: number;
  total: number;
  findings_so_far: number;
};

type LogEntry = {
  id: string;
  icon: string;
  text: string;
  timestamp: string;
  type: "status" | "hitl" | "progress" | "finding" | "done" | "error";
};

const STATUS_LABELS: Record<string, string> = {
  pending: "Pending",
  analysing: "Analysing target…",
  awaiting_approval: "Awaiting HITL approval",
  running: "Running attack agents",
  complete: "Complete",
  failed: "Failed",
  aborted: "Aborted",
};

const STATUS_ICONS: Record<string, string> = {
  pending: "⏳",
  analysing: "🔍",
  awaiting_approval: "👤",
  running: "⚡",
  complete: "✅",
  failed: "❌",
  aborted: "🛑",
};

function nowStr() {
  return new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function formatElapsed(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}m ${s}s`;
}

function deriveHitlPayload(assessment: any) {
  const priorities = assessment?.attack_surface?.owasp_priorities;
  if (assessment?.status !== "awaiting_approval" || !Array.isArray(priorities) || priorities.length === 0) {
    return null;
  }
  return {
    assessment_id: assessment.assessment_id,
    target_name: assessment.target_name,
    target_url: assessment.target_url,
    categories: priorities,
    estimated_duration_seconds: assessment.attack_surface?.estimated_duration_seconds || 0
  };
}


export function LiveDashboard({ assessmentId }: { assessmentId: string }) {
  const [assessment, setAssessment] = useState<any>(null);
  const [status, setStatus] = useState("pending");
  const [log, setLog] = useState<LogEntry[]>([]);
  const [progress, setProgress] = useState<Record<string, ProgressEntry>>({});
  const [findings, setFindings] = useState<any[]>([]);
  const [hitlPayload, setHitlPayload] = useState<any>(null);
  const [elapsed, setElapsed] = useState(0);
  const [showLog, setShowLog] = useState(false);
  const startRef = useRef<number | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const logSeqRef = useRef(0);

  // Elapsed timer — starts on first non-pending status
  function startTimer() {
    if (timerRef.current) return;
    startRef.current = Date.now();
    timerRef.current = setInterval(() => {
      setElapsed(Math.floor((Date.now() - (startRef.current || Date.now())) / 1000));
    }, 1000);
  }
  function stopTimer() {
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null; }
  }

  function addLog(icon: string, text: string, type: LogEntry["type"]) {
    const id = String(logSeqRef.current++);
    setLog((current) => [{ id, icon, text, timestamp: nowStr(), type }, ...current].slice(0, 40));
  }

  useEffect(() => {
    fetch(`/api/assessments/${assessmentId}`)
      .then((response) => response.json())
      .then((data) => {
        setAssessment(data);
        setStatus(data.status);
        setFindings(data.findings || []);
        setHitlPayload(deriveHitlPayload(data));
        if (data.status !== "pending" && data.status !== "complete" && data.status !== "failed" && data.status !== "aborted") {
          startTimer();
        }
      });

    const source = new EventSource(`/api/assess/${assessmentId}/stream`);

    source.addEventListener("status_update", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setStatus(payload.status);
      if (payload.status !== "awaiting_approval") setHitlPayload(null);
      if (payload.status !== "pending") startTimer();
      if (["complete", "failed", "aborted"].includes(payload.status)) stopTimer();
      const icon = STATUS_ICONS[payload.status] || "📋";
      addLog(icon, payload.message || STATUS_LABELS[payload.status] || payload.status, "status");
    });

    source.addEventListener("hitl_request", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setHitlPayload(payload);
      addLog("👤", `Review required — ${payload.target_name}`, "hitl");
    });

    source.addEventListener("attack_progress", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setProgress((current) => ({ ...current, [payload.category]: payload }));
      addLog("⚡", `${payload.category} · variant ${payload.variant}/${payload.total} · ${payload.findings_so_far} finding${payload.findings_so_far !== 1 ? "s" : ""}`, "progress");
    });

    source.addEventListener("finding_discovered", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      setFindings((current) => [payload.finding, ...current]);
      const sev = payload.finding?.severity || "INFO";
      const sevIcon = sev === "CRITICAL" ? "🚨" : sev === "HIGH" ? "⚠️" : sev === "MEDIUM" ? "🔶" : "🔷";
      addLog(sevIcon, `[${sev}] ${payload.finding?.title || "Finding discovered"}`, "finding");
    });

    source.addEventListener("assessment_complete", (event) => {
      const payload = JSON.parse((event as MessageEvent).data);
      stopTimer();
      setStatus("complete");
      addLog("✅", `Assessment complete · Overall risk: ${payload.overall_risk}`, "done");
      fetch(`/api/assessments/${assessmentId}`)
        .then((response) => response.json())
        .then((data) => {
          setAssessment(data);
          setFindings(data.findings || []);
          setHitlPayload(deriveHitlPayload(data));
        });
    });

    source.addEventListener("error", () => {
      addLog("❌", "Stream disconnected", "error");
    });

    return () => { source.close(); stopTimer(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assessmentId]);

  async function sendDecision(action: "approve" | "reject" | "modify", modifiedScope?: string[]) {
    await fetch(`/api/assess/${assessmentId}/hitl`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, modified_scope: modifiedScope })
    });
    if (action !== "reject") setHitlPayload(null);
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

  const isTerminal = ["complete", "failed", "aborted"].includes(status);
  const progressEntries = Object.values(progress);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      {/* Top status bar */}
      <section className="panel">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 16, flexWrap: "wrap" }}>
          <div>
            <span className="eyebrow">Assessment Dashboard</span>
            <h1 className="panel-title" style={{ marginTop: 8 }}>{assessment?.target_name || assessmentId}</h1>
            <span className="muted" style={{ fontSize: "0.85rem" }}>{assessment?.target_url}</span>
          </div>
          <div style={{ textAlign: "right" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, justifyContent: "flex-end" }}>
              {!isTerminal && status !== "pending" && <span className="live-dot" />}
              <strong>{STATUS_ICONS[status] || "⏳"} {STATUS_LABELS[status] || status}</strong>
            </div>
            <span className="muted" style={{ fontSize: "0.8rem", fontVariantNumeric: "tabular-nums" }}>
              {!isTerminal && elapsed > 0 && `⏱ ${formatElapsed(elapsed)}`}
              {isTerminal && elapsed > 0 && `Completed in ${formatElapsed(elapsed)}`}
            </span>
          </div>
        </div>

        {/* Severity summary — always visible, part of the top bar */}
        <div className="stat-row" style={{ marginTop: 14 }}>
          {["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"].map((level) => (
            <span className={`severity ${level}`} key={level}>
              {level}: {summary[level] || 0}
            </span>
          ))}
        </div>

        {/* Report buttons when done */}
        {status === "complete" && (
          <div className="button-row" style={{ marginTop: 14 }}>
            <a className="button" href={`/reports/${assessmentId}`}>Open report</a>
            <a className="button secondary" href={`/api/assessments/${assessmentId}/report.json`} target="_blank">JSON</a>
            <a className="button secondary" href={`/api/assessments/${assessmentId}/report.pdf`} target="_blank">PDF</a>
          </div>
        )}
      </section>

      {/* HITL panel — its own moment, only shown when needed */}
      {hitlPayload && (
        <section className="panel">
          <HITLPanel
            payload={hitlPayload}
            onApprove={() => sendDecision("approve")}
            onReject={() => sendDecision("reject")}
            onModify={(scope) => sendDecision("modify", scope)}
          />
        </section>
      )}

      {/* Compact agent-progress strip */}
      {progressEntries.length > 0 && (
        <section className="panel">
          <span className="eyebrow">Agents</span>
          <div className="agent-strip" style={{ marginTop: 12 }}>
            {progressEntries.map((entry) => (
              <div className="agent-chip" key={entry.category}>
                <div className="agent-chip-head">
                  <strong>{entry.category}</strong>
                  <span className="muted">
                    {entry.variant}/{entry.total}{entry.variant === entry.total && " ✓"}
                  </span>
                </div>
                <div className="progress-bar">
                  <span style={{ width: `${(entry.variant / entry.total) * 100}%` }} />
                </div>
                {entry.findings_so_far > 0 && (
                  <span style={{ color: "hsl(var(--destructive))", fontWeight: 700, fontSize: "0.78rem" }}>
                    {entry.findings_so_far} finding{entry.findings_so_far !== 1 ? "s" : ""}
                  </span>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Activity log — collapsed by default, the detailed audit trail */}
      <button type="button" className="log-toggle" onClick={() => setShowLog((v) => !v)}>
        {showLog ? "▾" : "▸"} Activity log {log.length > 0 && `(${log.length} events)`}
      </button>
      {showLog && (
        <div className="card" style={{ maxHeight: 320, overflowY: "auto" }}>
          {log.length === 0 ? (
            <p className="muted">Waiting for events…</p>
          ) : (
            log.map((entry) => (
              <div key={entry.id} style={{ display: "flex", gap: 8, alignItems: "flex-start", padding: "5px 0", borderBottom: "1px solid hsl(var(--border))" }}>
                <span style={{ fontSize: "1rem", flexShrink: 0 }}>{entry.icon}</span>
                <span style={{ flex: 1, fontSize: "0.84rem", lineHeight: 1.4 }}>{entry.text}</span>
                <span className="muted" style={{ fontSize: "0.75rem", flexShrink: 0, fontVariantNumeric: "tabular-nums" }}>{entry.timestamp}</span>
              </div>
            ))
          )}
        </div>
      )}

      {/* Findings — the primary content of this page */}
      <section>
        <h2 className="panel-title" style={{ marginBottom: 14 }}>
          Findings
          {findings.length > 0 && (
            <span className="muted" style={{ fontWeight: 400, fontSize: "0.85rem", marginLeft: 6 }}>({findings.length})</span>
          )}
        </h2>
        <div className="findings-grid">
          {findings.map((finding) => (
            <FindingCard compact finding={finding} key={finding.finding_id} />
          ))}
          {findings.length === 0 && (
            <div className="panel">
              <p className="muted">
                {isTerminal ? "No findings were recorded for this assessment." : "No findings yet — agents are running."}
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
