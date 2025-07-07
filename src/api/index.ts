import { fetch } from "@tauri-apps/plugin-http";
import { APIError, RateLimitError, UnauthorizedError } from "@/api/errors";

export enum HTTP_STATUS {
  OK = 200,
  CREATED = 201,
  UNAUTHORIZED = 401,
  TOO_MANY_REQUESTS = 429,
}

if (import.meta.env.VITE_BASE_URL === undefined) {
  throw new Error("Missing VITE_BASE_URL environment variable.");
}

export const BASE_URL = new URL(import.meta.env.VITE_BASE_URL);

export async function isAvailable(url: string | URL = BASE_URL) {
  let response: Response;
  try {
    response = await fetch(url, {
      method: "HEAD",
      signal: AbortSignal.timeout(1000),
    });
  } catch {
    return false;
  }

  return response.ok;
}

export function raiseForStatus(response: Response) {
  if (response.status === HTTP_STATUS.TOO_MANY_REQUESTS) {
    throw new RateLimitError("Rate limit exceeded.");
  }

  if (response.status === HTTP_STATUS.UNAUTHORIZED) {
    throw new UnauthorizedError("Unauthorized.");
  }

  if (![HTTP_STATUS.OK, HTTP_STATUS.CREATED].includes(response.status)) {
    throw new APIError(`${response.status} ${response.statusText}`);
  }
}
