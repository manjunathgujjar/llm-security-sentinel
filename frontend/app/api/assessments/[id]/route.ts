import { backendFetch } from "@/lib/backend";

export async function GET(_request: Request, context: { params: { id: string } }) {
  const response = await backendFetch(`/assessments/${context.params.id}`);
  return new Response(await response.text(), {
    status: response.status,
    headers: { "Content-Type": response.headers.get("Content-Type") || "application/json" }
  });
}

