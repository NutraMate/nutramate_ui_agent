import { BASE_URL, isAvailable, raiseForStatus } from ".";
import { NotAvailableError } from "./errors";
import { z } from "zod";

const EXTRACTION_URL = new URL("/rxs_extractor/upload-prescription", BASE_URL);
const EXTRACTION_TIMEOUT_MS = 60_000;
const DEFAULT_DATE = new Date(2000, 0, 1);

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
});

export const PatientSchema = z.object({
  "First-Name": z.string().default(""),
  "Last-Name": z.string().default(""),
  Phone: z.string().default(""),
  Gender: z.string().default(""),
  DOB: z.coerce.date().default(DEFAULT_DATE),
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
  Quantity: z.number().default(1),
  Refills: z.number().default(0),
  Days: z.number().default(1),
  Route: z.string().default(""),
  Special_Case: z.boolean().default(false),
  Additional_Action: z.string().default(""),
  "Start-Date": z.coerce.date().default(DEFAULT_DATE),
  "End-Date": z.coerce.date().default(DEFAULT_DATE),
});

export const PrescriptionSchema = z.object({
  "Doctor-Details": z.preprocess(removeEmptyFields, DoctorSchema.default({})),
  "Patient-Details": z.preprocess(removeEmptyFields, PatientSchema.default({})),
  "Medicine-Details": z
    .array(z.preprocess(removeEmptyFields, MedicineSchema))
    .default([]),
  "Prescription-Date": z.coerce.date().default(DEFAULT_DATE),
  "Start-Date": z.coerce.date().default(DEFAULT_DATE),
  "End-Date": z.coerce.date().default(DEFAULT_DATE),
  PDF: z.string().default(""),
});

type Prescription = z.infer<typeof PrescriptionSchema>;

const MOCK_PRESCRIPTION: Prescription = {
  "Doctor-Details": {
    Title: "Dr.",
    "First-Name": "John",
    "Last-Name": "Doe",
    Suffix: "",
    Phone: "123-456-7890",
    Fax: "123-456-7890",
    Address: "123 Main St",
  },
  "Patient-Details": {
    "First-Name": "Jane",
    "Last-Name": "Doe",
    Phone: "123-456-7890",
    Gender: "Female",
    DOB: DEFAULT_DATE,
    PHN: "123456789",
    Address: "123 Main St",
  },
  "Medicine-Details": [
    {
      BrandName: "Tylenol",
      GenericName: "Acetaminophen",
      SubstitutionAllowed: true,
      DIN: "123456789",
      PackSize: "10ml",
      Strength: "500mg",
      Form: "Tablet",
      Quantity: 1,
      Refills: 0,
      Days: 1,
      Route: "Oral",
      Special_Case: false,
      Additional_Action: "",
      "Start-Date": DEFAULT_DATE,
      "End-Date": DEFAULT_DATE,
      "Sig-Instruction": "Take 1 tablet daily",
    },
  ],
  "Prescription-Date": DEFAULT_DATE,
  "Start-Date": DEFAULT_DATE,
  "End-Date": DEFAULT_DATE,
  PDF: "JVBERi0xLjUKMSAwIG9iago8PC9UeXBlL0NhdGFsb2cvUGFnZXMgMiAwIFIKPj4KZW5kb2JqCjIgMCBvYmoKPDwvVHlwZS9QYWdlcy9LaWRzWzMgMCBSXS9Db3VudCAxPj4KZW5kb2JqCjMgMCBvYmoKPDwvVHlwZS9QYWdlL01lZGlhQm94WzAgMCA1OTUuMjggODQxLjg5XS9QYXJlbnQgMiAwIFIKPj4KZW5kb2JqCnhyZWYKMC00CjAwMDAwMDAwMDAgNjU1MzUgZiAKMDAwMDAwMDAxMCAwMDAwMCBuIAowMDAwMDAwMDU4IDAwMDAwIG4gCjAwMDAwMDAxMjIgMDAwMDAgbiAKdHJhaWxlcgo8PC9Sb290IDEgMCBSCi9TaXplIDQKPj4Kc3RhcnR4cmVmCjE3NQolJUVPRgo=",
};

/**
 * Extracts a prescription from a given image file using the extraction API.
 * @throws {NotAvailableError} If the extraction API is not available.
 * @throws {ZodError} If the response from the extraction API is invalid.
 * @throws {ResponseError} If the response status code is not ok.
 * @returns The extracted prescription as a {@link Prescription} object.
 */
export async function extractPrescription(file: File): Promise<Prescription> {
  // TODO: remove mock extraction
  await new Promise((resolve) => setTimeout(resolve, 3000));
  return PrescriptionSchema.parse({
    ...MOCK_PRESCRIPTION,
    nameType: "Generic Name",
  });

  // if (!isAvailable(EXTRACTION_URL)) {
  //   throw new NotAvailableError("Extraction API is not available.");
  // }

  // const formData = new FormData();
  // formData.append("prescription_file", file);

  // let response: Response;
  // try {
  //   response = await fetch(EXTRACTION_URL, {
  //     method: "POST",
  //     body: formData,
  //     signal: AbortSignal.timeout(EXTRACTION_TIMEOUT_MS),
  //   });
  // } catch (e) {
  //   if (e instanceof Error && ["AbortError", "TimeoutError"].includes(e.name)) {
  //     throw new NotAvailableError("Extraction API is not available.");
  //   }
  //   throw e;
  // }

  // raiseForStatus(response);

  // const json = await response.json();

  // return PrescriptionSchema.parse({
  //   ...json,
  //   nameType:
  //     json.GenericName.length > 0 && json.SubstitutionAllowed
  //       ? "Generic Name"
  //       : "Brand Name",
  // });
}
