import { backendFetch } from "@/lib/backend";

export async function GET() {
  const response = await backendFetch("/assessments");
  return new Response(await response.text(), {
    status: response.status,
    headers: { "Content-Type": response.headers.get("Content-Type") || "application/json" }
  });
}
