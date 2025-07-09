import { fetch } from "@tauri-apps/plugin-http";
import {
  APIError,
  NotAvailableError,
  RateLimitError,
  UnauthorizedError,
} from "@/api/errors";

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

/**
 * Throws a NotAvailableError if the given URL is not available.
 *
 * This method will make a HEAD request to the given URL and check if the response
 * is OK. If the request times out or the response is not OK, a
 * NotAvailableError is thrown.
 *
 * @param url The URL to check. Defaults to the VITE_BASE_URL environment variable.
 */
export async function raiseIfNotAvailable(url: string | URL = BASE_URL) {
  let response: Response | null = null;
  try {
    response = await fetch(url, {
      method: "HEAD",
      signal: AbortSignal.timeout(1000),
    });
  } catch {
    response = null;
  }

  if (response === null || !response.ok) {
    throw new NotAvailableError(`${url} is not available.`);
  }
}

/**
 * Throws an error based on the status code of the given Response object.
 *
 * @throws {RateLimitError} If the status code is 429 (Too Many Requests).
 * @throws {UnauthorizedError} If the status code is 401 (Unauthorized).
 * @throws {APIError} If the status code is anything else.
 *
 * @param response The Response object to raise an error for.
 */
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
