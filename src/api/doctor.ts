import type { User } from "@/stores/auth";
import { VITE_DOCTOR_HOST } from "@/utils/env";
import { readText } from "./file-system";
import { authFetch, raiseForStatus } from ".";
import { z } from "zod";
import camelcaseKeys from "camelcase-keys";
import snakecaseKeys from "snakecase-keys";

const DOCTOR_UPLOAD_URL = new URL("/api/doctors/upload/", VITE_DOCTOR_HOST);

const DOCTOR_COUNT_TIMEOUT_MS = 60_000;
const DOCTOR_SEARCH_TIMEOUT_MS = 60_000;
const DOCTOR_UPLOAD_TIMEOUT_MS = 60_000;

const CountSchema = z.object({ count: z.number() });

/**
 * Retrieve the count of doctors for the given pharmacy.
 *
 * @param user The user to perform the query as.
 *
 * @returns The count of doctors.
 */
export async function count(user: User): Promise<number> {
  const response = await authFetch(
    new URL(
      `api/doctors/count?pharmacy_id=${user.accountId}`,
      VITE_DOCTOR_HOST,
    ),
    {
      signal: AbortSignal.timeout(DOCTOR_COUNT_TIMEOUT_MS),
    },
  );

  raiseForStatus(response);

  return CountSchema.parse(await response.json()).count;
}

interface SearchOptions {
  limit?: number;
}

const SearchResultSchema = z.array(
  z.object({
    name: z.string(),
    firstName: z.string(),
    lastName: z.string(),
    aliases: z.array(z.string()),
    phone: z.string().nullable(),
    city: z.string().nullable(),
    similarity: z.number(),
  }),
);

export type SearchResult = z.infer<typeof SearchResultSchema>;

export async function search(
  user: User,
  name: string,
  options?: SearchOptions,
) {
  const { limit = 10 } = options ?? {};

  const url = new URL(`api/doctors/search/`, VITE_DOCTOR_HOST);

  const response = await authFetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(
      snakecaseKeys({
        pharmacy_id: user.accountId,
        doctorName: name,
        listCount: limit,
      }),
    ),
    signal: AbortSignal.timeout(DOCTOR_SEARCH_TIMEOUT_MS),
  });

  raiseForStatus(response);

  return await SearchResultSchema.parseAsync(
    camelcaseKeys(await response.json()),
  );
}

/**
 * Upload a doctor CSV to the server.
 *
 * @param user The user to perform the upload as.
 * @param path The path to the CSV file to upload.
 */

export async function upload(user: User, path: string) {
  const content = await readText(path);
  const file = new Blob([content], { type: "text/csv" });

  const formData = new FormData();
  formData.append("pharmacy_id", user.accountId);
  formData.append("file", file);

  const response = await authFetch(DOCTOR_UPLOAD_URL, {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(DOCTOR_UPLOAD_TIMEOUT_MS),
  });

  raiseForStatus(response);
}
