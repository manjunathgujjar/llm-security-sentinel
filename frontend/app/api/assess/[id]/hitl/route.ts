import { backendFetch } from "@/lib/backend";

export async function POST(request: Request, context: { params: { id: string } }) {
  const payload = await request.text();
  const response = await backendFetch(`/assess/${context.params.id}/hitl`, {
    method: "POST",
    body: payload
  });
  return new Response(await response.text(), {
    status: response.status,
    headers: { "Content-Type": response.headers.get("Content-Type") || "application/json" }
  });
}

