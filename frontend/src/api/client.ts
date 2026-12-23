const API_BASE = "/api";

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  aiKey?: string
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (aiKey) {
    headers.set("X-AI-Key", aiKey);
  }

  const resp = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (!resp.ok) {
    throw new Error(`API error ${resp.status}`);
  }
  return resp.json() as Promise<T>;
}
