"use server";

import { isRecord } from "@/utils";
import { BASE_URL, isAvailable, raiseForStatus } from ".";
import { NotAvailableError } from "./errors";

const EXTRACTION_URL = new URL("/rxs_extractor/upload-prescription", BASE_URL);

const EXTRACTION_TIMEOUT_MS = 60_000;

/**
 * Extracts a prescription from a given image Uint8Array.
 *
 * @param buffer - The image buffer from which to extract a prescription.
 * @returns A promise that resolves to the extracted prescription as a JSON object.
 * @throws {NotAvailableError} If the extraction API is not available.
 */
export async function extractPrescription(
  buffer: Uint8Array,
): Promise<Record<string, unknown>> {
  if (!isAvailable(EXTRACTION_URL)) {
    throw new NotAvailableError("Extraction API is not available.");
  }

  const formData = new FormData();
  formData.append("prescription_file", new Blob([buffer]));

  let response: Response;
  try {
    response = await fetch(EXTRACTION_URL, {
      method: "POST",
      body: formData,
      signal: AbortSignal.timeout(EXTRACTION_TIMEOUT_MS),
    });
  } catch (e) {
    if (e instanceof Error && ["AbortError", "TimeoutError"].includes(e.name)) {
      throw new NotAvailableError("Extraction API is not available.");
    }
    throw e;
  }

  raiseForStatus(response);

  let json = await response.json();

  if (!isRecord(json)) {
    json = {};
  }

  return json;
}
