import { AssessmentWizard } from "@/components/AssessmentWizard";


export default function NewAssessmentPage() {
  return (
    <main className="page-shell">
      <section className="hero" style={{ marginBottom: 24 }}>
        <span className="eyebrow">New Assessment</span>
        <h1 style={{ fontSize: "clamp(2rem, 4vw, 2.8rem)" }}>Configure a target and start testing.</h1>
        <p>Point Sentinel at a chat endpoint, choose a scope, and review the plan before anything runs.</p>
      </section>
      <AssessmentWizard />
    </main>
  );
}
