import { LiveDashboard } from "@/components/LiveDashboard";


export default function AssessmentPage({ params }: { params: { id: string } }) {
  return (
    <main className="page-shell">
      <LiveDashboard assessmentId={params.id} />
    </main>
  );
}

