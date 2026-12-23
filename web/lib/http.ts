/** Same-origin path that next.config.ts forwards to the API. */
export const BASE_URL = "/backend";

export const UNAUTHORIZED_EVENT = "jobos:unauthorized";

/** status 0 means the server could not be reached or did not answer in time. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

async function readDetail(res: Response): Promise<string> {
  try {
    const { detail } = await res.json();
    if (typeof detail === "string") return detail;
    // FastAPI validation errors: [{ loc, msg }, …]
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  } catch {
    /* not JSON: the proxy answers in plain text when the API is down */
  }
  return res.status >= 500
    ? "The server is not responding properly."
    : `Request failed (${res.status}).`;
}

export async function request<T>(
  path: string,
  init: RequestInit & { json?: unknown; timeoutMs?: number } = {},
): Promise<T> {
  const { json, timeoutMs = 10_000, ...rest } = init;
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...rest,
      ...(json !== undefined && {
        body: JSON.stringify(json),
        headers: { "Content-Type": "application/json" },
      }),
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server.");
  }
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith("/api/auth/")) {
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
    }
    throw new ApiError(res.status, await readDetail(res));
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}
