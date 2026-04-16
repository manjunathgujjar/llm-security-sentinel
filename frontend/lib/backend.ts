const backendBaseUrl =
  process.env.SENTINEL_BACKEND_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

const apiKey = process.env.SENTINEL_API_KEY || "change-me";

export async function backendFetch(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers || {});
  headers.set("Authorization", `Bearer ${apiKey}`);
  if (!headers.has("Content-Type") && init?.body) {
    headers.set("Content-Type", "application/json");
  }

  return fetch(`${backendBaseUrl}${path}`, {
    ...init,
    headers,
    cache: "no-store"
  });
}
