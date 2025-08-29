import type { User } from "@/stores/auth";
import { VITE_DRUG_HOST } from "@/utils/env";
import { readText } from "./file-system";
import { authFetch, raiseForStatus } from ".";
import { z } from "zod";

const DRUG_UPLOAD_URL = new URL("api/pharmacy-drug/upload/", VITE_DRUG_HOST);

const DRUG_COUNT_TIMEOUT_MS = 60_000;
const DRUG_UPLOAD_TIMEOUT_MS = 60_000;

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
export async function getDrugCount(user: User): Promise<DrugCount> {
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
