import { raiseForStatus } from ".";
import { NotAvailableError } from "./errors";
import { z } from "zod";
import { VITE_EXTRACTOR_HOST } from "@/utils/env";
import { fetch } from "@tauri-apps/plugin-http";
import type { User } from "@/stores/auth";

const EXTRACTOR_HOST = new URL(VITE_EXTRACTOR_HOST);

const EXTRACTOR_URL = new URL("/api/prescriptions/extract/", EXTRACTOR_HOST);
const EXTRACTION_TIMEOUT_MS = 300_000;

function removeEmptyFields(arg: unknown): unknown {
  if (typeof arg !== "object" || arg === null || Array.isArray(arg)) {
    return arg;
  }

  const obj = { ...arg } as Record<string, unknown>;
  for (const key in obj) {
    if (obj[key] === "") {
      obj[key] = undefined;
    }
  }

  return obj;
}

export const DoctorSchema = z.object({
  Title: z.string().default(""),
  "First-Name": z.string().default(""),
  "Last-Name": z.string().default(""),
  Suffix: z.string().default(""),
  Phone: z.string().default(""),
  Fax: z.string().default(""),
  Address: z.string().default(""),
  Similarity: z.number().default(0),
});

export const PatientSchema = z.object({
  "First-Name": z.string().default(""),
  "Last-Name": z.string().default(""),
  Phone: z.string().default(""),
  Gender: z.string().default(""),
  PHN: z.string().default(""),
  Address: z.string().default(""),
});

export const MedicineSchema = z.object({
  BrandName: z.string().default(""),
  GenericName: z.string().default(""),
  SubstitutionAllowed: z.boolean().default(false),
  "Sig-Instruction": z.string().default(""),
  DIN: z.string().default(""),
  PackSize: z.string().default(""),
  Strength: z.string().default(""),
  Form: z.string().default(""),
  FormSimilarity: z.number().default(0),
  Quantity: z.number().default(1),
  Refills: z.number().default(0),
  Days: z.number().default(1),
  Route: z.string().default(""),
  Special_Case: z
    .preprocess((val) => {
      if (typeof val === "boolean") {
        return val;
      }

      if (val === "true") {
        return true;
      }

      return false;
    }, z.boolean())
    .default(false),
  Additional_Action: z.string().default(""),
  Status: z.enum(["Active", "In-Active", "Not-Found"]).default("Not-Found"),
  PageNum: z.number().default(1),
});

export const PrescriptionSchema = z.object({
  "Doctor-Details": z.preprocess(removeEmptyFields, DoctorSchema.default({})),
  "Patient-Details": z.preprocess(removeEmptyFields, PatientSchema.default({})),
  "Medicine-Details": z
    .array(z.preprocess(removeEmptyFields, MedicineSchema))
    .default([]),
  PageCount: z.number().default(0),
  PDF: z.string().default(""),
});

export type Prescription = z.infer<typeof PrescriptionSchema>;

/**
 * Extracts a prescription from a given image file using the extraction API.
 *
 * @param file - The image file to extract the prescription from.
 *
 * @throws {NotAvailableError} If the extraction API is not available.
 * @throws {ZodError} If the response from the extraction API is invalid.
 * @throws {ResponseError} If the response status code is not ok.
 * @returns The extracted prescription as a {@link Prescription} object.
 */
export async function extractPrescription(
  file: File,
  user: User,
): Promise<Prescription> {
  const formData = new FormData();

  formData.append("pharmacy_id", user.accountId);
  formData.append("document", file);

  let response: Response;
  try {
    response = await fetch(EXTRACTOR_URL, {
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

  return PrescriptionSchema.parse((await response.json()).extracted);
}
