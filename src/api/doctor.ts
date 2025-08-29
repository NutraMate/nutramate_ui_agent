import type { User } from "@/stores/auth";
import { VITE_DOCTOR_HOST } from "@/utils/env";
import { readText } from "./file-system";
import { authFetch, raiseForStatus } from ".";

const DOCTOR_UPLOAD_URL = new URL("/api/doctors/upload/", VITE_DOCTOR_HOST);
const DOCTOR_UPLOAD_TIMEOUT_MS = 60_000;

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
