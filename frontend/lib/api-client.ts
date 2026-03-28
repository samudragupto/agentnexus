const BACKEND_URL = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";

interface ApiOptions {
  method?: string;
  body?: unknown;
  accessToken?: string;
}

export async function backendFetch(
  path: string,
  options: ApiOptions = {}
): Promise<Response> {
  const { method = "GET", body, accessToken } = options;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };

  if (accessToken) {
    headers["Authorization"] = `Bearer ${accessToken}`;
  }

  const fetchOptions: RequestInit = {
    method,
    headers,
  };

  if (body) {
    fetchOptions.body = JSON.stringify(body);
  }

  return fetch(`${BACKEND_URL}${path}`, fetchOptions);
}

export async function backendGet(path: string, accessToken: string) {
  const response = await backendFetch(path, { accessToken });
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  return response.json();
}

export async function backendPost(
  path: string,
  body: unknown,
  accessToken: string
) {
  const response = await backendFetch(path, {
    method: "POST",
    body,
    accessToken,
  });
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  return response.json();
}