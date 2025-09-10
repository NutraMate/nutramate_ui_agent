import type { User } from "@/stores/auth";
import { VITE_DRUG_HOST } from "@/utils/env";
import { readText } from "./file-system";
import { authFetch, raiseForStatus } from ".";
import { z } from "zod";
import camelcaseKeys from "camelcase-keys";

const DRUG_UPLOAD_URL = new URL("api/pharmacy-drug/upload/", VITE_DRUG_HOST);

const DRUG_FORM_TIMEOUT_MS = 60_000;
const DRUG_COUNT_TIMEOUT_MS = 60_000;
const DRUG_UPLOAD_TIMEOUT_MS = 60_000;
const DRUG_SEARCH_TIMEOUT_MS = 60_000;

const DrugCountSchema = z.object({
  total: z.number(),
  active: z.number(),
  inactive: z.number(),
});

export type DrugCount = z.infer<typeof DrugCountSchema>;

/**
 * Retrieve the counts of drugs for the given pharmacy.
 *
 * @param user The user to perform the query as.
 *
 * @returns An object containing the total, active and inactive counts of drugs.
 */
export async function count(user: User): Promise<DrugCount> {
  const response = await authFetch(
    new URL(
      `api/pharmacy-drug/count?pharmacy_id=${user.accountId}`,
      VITE_DRUG_HOST,
    ),
    {
      signal: AbortSignal.timeout(DRUG_COUNT_TIMEOUT_MS),
    },
  );
  raiseForStatus(response);
  return DrugCountSchema.parse(await response.json());
}

const StandardFormSchema = z.object({
  standardForm: z.string(),
  score: z.number(),
});

export type StandardForm = z.infer<typeof StandardFormSchema>;

/**
 * Resolves a drug form name to its standard form.
 *
 * @param form The drug form name to resolve.
 *
 * @returns An object containing the standard form name and its similarity
 * score.
 */
export async function toStandardForm(form: string) {
  const response = await authFetch(
    new URL("api/drug-form/resolve/", VITE_DRUG_HOST),
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ drug_form: form }),
      signal: AbortSignal.timeout(DRUG_FORM_TIMEOUT_MS),
    },
  );

  raiseForStatus(response);

  return StandardFormSchema.parse(camelcaseKeys(await response.json()));
}

/**
 * Upload a drug CSV to the server.
 *
 * @param user The user to perform the upload as.
 * @param path The path to the CSV file to upload.
 * @param isActive Whether to upload the CSV as active or not.
 */
export async function upload(user: User, path: string, isActive: boolean) {
  const content = await readText(path);
  const file = new Blob([content], { type: "text/csv" });

  const formData = new FormData();
  formData.append("pharmacy_id", user.accountId);
  formData.append("is_active", isActive.toString());
  formData.append("file", file);

  const response = await authFetch(DRUG_UPLOAD_URL, {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(DRUG_UPLOAD_TIMEOUT_MS),
  });

  raiseForStatus(response);
}

interface SearchOptions {
  type?: "generic" | "brand";
  limit?: number;
}

const SearchResultSchema = z.array(
  z.object({
    din: z.string(),
    genericName: z.string(),
    brandName: z.string(),
    drug: z.string(),
    packSize: z.string(),
    form: z.string(),
    strength: z.string(),
    route: z.string(),
    isActive: z.boolean(),
    similarity: z.number(),
  }),
);

export type SearchResult = z.infer<typeof SearchResultSchema>;

/**
 * Search for drugs by their name.
 *
 * @param user The user to perform the search as.
 * @param name The name to search for.
 * @param options An object containing options.
 * @param options.type The type to search for. One of "generic" or "brand". Defaults to "generic".
 * @param options.limit The maximum number of results to return. Defaults to 10.
 *
 * @returns A list of search results.
 */
export async function search(
  user: User,
  name: string,
  options?: SearchOptions,
) {
  const { type = "generic", limit = 10 } = options ?? {};

  let url = new URL(
    `api/pharmacy-drug/search-generic?pharmacy_id=${user.accountId}&generic=${name}&limit=${limit}`,
    VITE_DRUG_HOST,
  );

  if (type === "brand") {
    url = new URL(
      `api/pharmacy-drug/search-brand?pharmacy_id=${user.accountId}&brand=${name}&limit=${limit}`,
      VITE_DRUG_HOST,
    );
  }

  const response = await authFetch(url, {
    signal: AbortSignal.timeout(DRUG_SEARCH_TIMEOUT_MS),
  });

  raiseForStatus(response);

  return SearchResultSchema.parse(camelcaseKeys(await response.json()));
}
