import { ReportViewer } from "@/components/ReportViewer";


export default function ReportPage({ params }: { params: { id: string } }) {
  return (
    <main className="page-shell">
      <ReportViewer assessmentId={params.id} />
    </main>
  );
}

