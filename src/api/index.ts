import { fetch } from "@tauri-apps/plugin-http";
import {
  APIError,
  NotAvailableError,
  RateLimitError,
  UnauthorizedError,
} from "@/api/errors";
import { useAuthStore } from "@/stores/auth";
import { error } from "@tauri-apps/plugin-log";

/**
 * Makes a request to the given URL using the current access token.
 *
 * If the access token is expired, this method will
 * first call the refresh endpoint to obtain a new access token and then
 * make the original request again.
 *
 * @param args The arguments to pass to the fetch function.
 * @returns A promise that resolves to the response of the request.
 */
export async function authFetch(...args: Parameters<typeof fetch>) {
  return useAuthStore.getState().authFetch(...args);
}

export enum HTTP_STATUS {
  OK = 200,
  CREATED = 201,
  UNAUTHORIZED = 401,
  TOO_MANY_REQUESTS = 429,
  BAD_GATEWAY = 502,
}

/**
 * Throws a NotAvailableError if the given URL is not available.
 *
 * This method will make a HEAD request to the given URL and check if the response
 * is OK. If the request times out or the response is not OK, a
 * NotAvailableError is thrown.
 *
 * @param url The URL to check.
 */
export async function raiseIfNotAvailable(url: string | URL) {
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
    response.text().then((text) => {
      console.error(text);
      error(text);
    });
    throw new APIError(`${response.status} ${response.statusText}`);
  }
}
