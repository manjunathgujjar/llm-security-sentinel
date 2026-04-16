import { backendFetch } from "@/lib/backend";

export async function GET(_request: Request, context: { params: { id: string } }) {
  const response = await backendFetch(`/assessments/${context.params.id}/report.json`);
  return new Response(await response.arrayBuffer(), {
    status: response.status,
    headers: { "Content-Type": "application/json" }
  });
}

