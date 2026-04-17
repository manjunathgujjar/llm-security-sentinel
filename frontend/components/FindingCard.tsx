"use client";

type FindingCardProps = {
  finding: any;
  compact?: boolean;
  onReplay?: (findingId: string) => void;
};


export function FindingCard({ finding, compact = false, onReplay }: FindingCardProps) {
  return (
    <article className="finding-card card">
      <span className={`severity ${finding.severity}`}>{finding.severity}</span>
      <strong>{finding.title}</strong>
      <span className="muted">{finding.category}</span>
      <span className="muted">Confidence: {finding.confidence}</span>
      {compact ? (
        <pre>{finding.target_response}</pre>
      ) : (
        <>
          <div>
            <strong>Attack Input</strong>
            <pre>{finding.attack_input}</pre>
          </div>
          <div>
            <strong>Target Response</strong>
            <pre>{finding.target_response}</pre>
          </div>
          <p>{finding.remediation_short}</p>
        </>
      )}
      {onReplay ? (
        <div className="button-row">
          <button className="button secondary" onClick={() => onReplay(finding.finding_id)}>Replay finding</button>
        </div>
      ) : null}
    </article>
  );
}
