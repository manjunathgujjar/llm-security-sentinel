import { backendFetch } from "@/lib/backend";

export async function POST(request: Request, context: { params: { id: string } }) {
  const payload = await request.text();
  const response = await backendFetch(`/findings/${context.params.id}/replay`, {
    method: "POST",
    body: payload
  });
  return new Response(await response.text(), {
    status: response.status,
    headers: { "Content-Type": response.headers.get("Content-Type") || "application/json" }
  });
}
