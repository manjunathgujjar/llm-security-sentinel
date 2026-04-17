import { backendFetch } from "@/lib/backend";


export const dynamic = "force-dynamic";


export default async function HistoryPage({
  searchParams
}: {
  searchParams?: { page?: string; status?: string; target_name?: string };
}) {
  const page = Number(searchParams?.page || "1");
  const query = new URLSearchParams({ page: String(page), per_page: "10" });
  if (searchParams?.status) {
    query.set("status", searchParams.status);
  }
  if (searchParams?.target_name) {
    query.set("target_name", searchParams.target_name);
  }
  const response = await backendFetch(`/assessments?${query.toString()}`);
  const payload = response.ok ? await response.json() : { items: [], total: 0, page, per_page: 10 };
  const assessments = payload.items || [];
  const totalPages = Math.max(1, Math.ceil((payload.total || 0) / (payload.per_page || 10)));

  return (
    <main className="page-shell">
      <section className="hero">
        <span className="eyebrow">Assessment History</span>
        <h1>Recent runs, findings, and report links.</h1>
        <p>
          Every completed assessment remains replayable. Use this view to revisit findings, download reports, and compare
          outcomes across local and Docker-backed runs.
        </p>
      </section>

      <section className="grid">
        {assessments.length === 0 ? (
          <div className="panel"><p className="muted">No assessments recorded yet.</p></div>
        ) : (
          assessments.map((assessment: any) => (
            <article className="panel" key={assessment.assessment_id}>
              <div className="button-row" style={{ justifyContent: "space-between" }}>
                <div>
                  <h2 className="panel-title">{assessment.target_name}</h2>
                  <p className="muted">{assessment.target_url}</p>
                </div>
                <span className={`severity ${assessment.overall_risk || "INFORMATIONAL"}`}>
                  {assessment.overall_risk || "INFORMATIONAL"}
                </span>
              </div>
              <div className="chip-row" style={{ marginTop: 12 }}>
                <span className="chip">Status: {assessment.status}</span>
                <span className="chip">Mode: {assessment.runtime_mode}</span>
                <span className="chip">Findings: {assessment.findings?.length || 0}</span>
              </div>
              <div className="button-row" style={{ marginTop: 16 }}>
                <a className="button" href={`/assess/${assessment.assessment_id}`}>Open Dashboard</a>
                <a className="button secondary" href={`/reports/${assessment.assessment_id}`}>Open Report</a>
              </div>
            </article>
          ))
        )}
      </section>
      <div className="button-row" style={{ marginTop: 20 }}>
        <a className="button secondary" href={`/history?page=${Math.max(1, page - 1)}`}>Previous</a>
        <span className="chip">Page {page} of {totalPages}</span>
        <a className="button secondary" href={`/history?page=${Math.min(totalPages, page + 1)}`}>Next</a>
      </div>
    </main>
  );
}
