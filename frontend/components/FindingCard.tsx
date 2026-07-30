"use client";

import { useState } from "react";

type FindingCardProps = {
  finding: any;
  compact?: boolean;
  onReplay?: (findingId: string) => void;
  replayingId?: string | null;
};


export function FindingCard({ finding, compact = false, onReplay, replayingId }: FindingCardProps) {
  const [expanded, setExpanded] = useState(false);
  const isReplaying = replayingId === finding.finding_id;

  return (
    <article className="finding-card card">
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <span className={`severity ${finding.severity}`}>{finding.severity}</span>
          <strong>{finding.title}</strong>
        </div>
        <span className="muted" style={{ fontSize: "0.8rem", flexShrink: 0 }}>{finding.category}</span>
      </div>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 4 }}>
        <span className="chip" style={{ fontSize: "0.8rem", padding: "4px 10px" }}>
          Confidence: {typeof finding.confidence === "number" ? `${Math.round(finding.confidence * 100)}%` : finding.confidence}
        </span>
        {finding.cvss_adapted_score != null && (
          <span className="chip" style={{ fontSize: "0.8rem", padding: "4px 10px" }}>
            CVSS: {finding.cvss_adapted_score.toFixed(1)}
          </span>
        )}
      </div>

      {compact ? (
        <pre style={{ marginTop: 8, fontSize: "0.82rem" }}>{finding.target_response}</pre>
      ) : (
        <>
          <div style={{ marginTop: 10 }}>
            <strong style={{ fontSize: "0.88rem" }}>Attack Input</strong>
            <pre style={{ marginTop: 6, fontSize: "0.82rem" }}>{finding.attack_input}</pre>
          </div>
          <div style={{ marginTop: 10 }}>
            <strong style={{ fontSize: "0.88rem" }}>Target Response</strong>
            <pre style={{ marginTop: 6, fontSize: "0.82rem" }}>{finding.target_response}</pre>
          </div>

          {/* Remediation */}
          {finding.remediation_short && (
            <div style={{ marginTop: 10 }}>
              <strong style={{ fontSize: "0.88rem" }}>Remediation</strong>
              <p style={{ margin: "4px 0 0", fontSize: "0.88rem" }}>{finding.remediation_short}</p>
              {finding.remediation_detailed && (
                <>
                  <button
                    className="button secondary"
                    style={{ marginTop: 8, padding: "6px 12px", fontSize: "0.82rem" }}
                    onClick={() => setExpanded((v) => !v)}
                  >
                    {expanded ? "Hide detail" : "Show detailed guidance"}
                  </button>
                  {expanded && (
                    <pre style={{ marginTop: 8, fontSize: "0.82rem", whiteSpace: "pre-wrap" }}>{finding.remediation_detailed}</pre>
                  )}
                </>
              )}
            </div>
          )}
        </>
      )}

      {onReplay ? (
        <div className="button-row" style={{ marginTop: 10 }}>
          <button
            className="button secondary"
            onClick={() => onReplay(finding.finding_id)}
            disabled={isReplaying || replayingId != null}
          >
            {isReplaying ? "Replaying…" : "Replay finding"}
          </button>
        </div>
      ) : null}
    </article>
  );
}
