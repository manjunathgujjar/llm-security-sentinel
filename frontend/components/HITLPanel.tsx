"use client";

import { useEffect, useState } from "react";


type HITLCategory = {
  category: string;
  rationale: string;
  num_variants: number;
};

type HITLPanelProps = {
  payload: {
    categories?: HITLCategory[];
    estimated_duration_seconds?: number;
  };
  onApprove: () => void;
  onReject: () => void;
  onModify: (scope: string[]) => void;
};


export function HITLPanel({ payload, onApprove, onReject, onModify }: HITLPanelProps) {
  const [selectedScope, setSelectedScope] = useState<string[]>(payload.categories?.map((category) => category.category) || []);

  useEffect(() => {
    setSelectedScope(payload.categories?.map((category) => category.category) || []);
  }, [payload]);

  function toggleCategory(category: string) {
    setSelectedScope((current) =>
      current.includes(category)
        ? current.filter((item) => item !== category)
        : [...current, category]
    );
  }

  return (
    <div className="card" style={{ marginTop: 18 }}>
      <h2 className="panel-title">Attack Plan Review Required</h2>
      <div className="progress-list" style={{ flexDirection: "column" as const, marginTop: 12 }}>
        {payload.categories?.map((category) => (
          <label key={category.category} className={`choice-card ${selectedScope.includes(category.category) ? "selected" : ""}`}>
            <input
              type="checkbox"
              checked={selectedScope.includes(category.category)}
              onChange={() => toggleCategory(category.category)}
            />
            <span>
              <strong>{category.category}</strong>
              <div className="muted">{category.rationale}</div>
              <div className="muted">{category.num_variants} variants planned</div>
            </span>
          </label>
        ))}
      </div>
      <p className="muted">Estimated duration: {payload.estimated_duration_seconds}s</p>
      <div className="button-row">
        <button className="button" onClick={onApprove}>Approve</button>
        <button className="button secondary" onClick={() => onModify(selectedScope)} disabled={selectedScope.length === 0}>
          Approve Modified Scope
        </button>
        <button className="button warn" onClick={onReject}>Abort</button>
      </div>
    </div>
  );
}
