import { backendFetch } from "@/lib/backend";

export async function GET(_request: Request, context: { params: { id: string } }) {
  const response = await backendFetch(`/assess/${context.params.id}/stream`);
  return new Response(response.body, {
    status: response.status,
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive"
    }
  });
}

