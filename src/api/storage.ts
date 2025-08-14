import * as FileSystem from "@/api/file-system";
import { basename, join, normalize } from "@tauri-apps/api/path";
import { z } from "zod";

import {
  extractPrescription as extractRawPrescription,
  PatientSchema as BasePatientSchema,
  MedicineSchema as BaseMedicineSchema,
  DoctorSchema,
  PrescriptionSchema as BasePrescriptionSchema,
  type Prescription as BasePrescription,
} from "./extractor";
import { error, info, warn } from "@tauri-apps/plugin-log";
import { NotAvailableError, RateLimitError, UnauthorizedError } from "./errors";
import { toast } from "sonner";
import { decodeBase64, getUniquePath } from "./commands";
import { invoke } from "@tauri-apps/api/core";
// import { WINDOWS_VERSION } from "@/utils/constants";
import { toEncryptedPath } from "./crypto";

const PRESCRIPTION_EXTRACTED_FILE_NAME = toEncryptedPath("extraction.json");
const PRESCRIPTION_JSON_FILE_NAME = toEncryptedPath("prescription.json");
const PRESCRIPTION_PDF_FILE_NAME = toEncryptedPath("sample.pdf");

export type Doctor = Readonly<z.infer<typeof DoctorSchema>>;

export const PatientSchema = BasePatientSchema.transform((obj) => ({
  ...obj,
  fullName() {
    return `${obj["First-Name"]} ${obj["Last-Name"]}`.trim();
  },
}));

export type Patient = Readonly<z.infer<typeof PatientSchema>>;

export const MedicineSelectionSchema = z.enum([
  "Regular",
  "Generic (highest on-hand)",
  "Brand (highest cost)",
  "Priority Drug",
]);

export type MedicineSelection = z.infer<typeof MedicineSelectionSchema>;

export const MedicineStatusSchema = z.enum([
  "Auto",
  "Fill",
  "Unfill",
  "Not Disp",
  "Stock Trans",
]);

export type MedicineStatus = z.infer<typeof MedicineStatusSchema>;

export const MedicineSchema = BaseMedicineSchema.extend({
  SelectBy: MedicineSelectionSchema.default(MedicineSelectionSchema.options[0]),
  "Rx-Status": MedicineStatusSchema.default(MedicineStatusSchema.options[0]),
  Disp_In_Pack_Size: z.boolean().default(false),
  isReviewed: z.boolean().default(false),
}).transform((obj) => {
  return {
    ...obj,
    Name:
      obj.SelectBy === "Brand (highest cost)" ? obj.BrandName : obj.GenericName,
  };
});
export type Medicine = Readonly<z.infer<typeof MedicineSchema>>;

function getAdjudicationOptions() {
  // if (WINDOWS_VERSION.major === 10) {
  //   return ["Fill Later", "Fill Now"] as const;
  // }
  // if (WINDOWS_VERSION.major === 11) {
  //   return ["Finalize Work Order"] as const;
  // }
  return ["Fill Later", "Fill Now", "Finalize Work Order"] as const;
}

export const adjudicationDecisionOptions = getAdjudicationOptions();

export const AdjudicationDecisionSchema = z.enum(adjudicationDecisionOptions);

export type AdjudicationDecision = z.infer<typeof AdjudicationDecisionSchema>;

export const PrescriptionStatusSchema = z.enum([
  "notReviewed",
  "reviewed",
  "failed",
  "success",
]);

export type PrescriptionStatus = z.infer<typeof PrescriptionStatusSchema>;

export const PrescriptionSchema = BasePrescriptionSchema.omit({
  PDF: true,
})
  .extend({
    "Doctor-Details": DoctorSchema.default({}),
    "Patient-Details": PatientSchema.default({}),
    "Medicine-Details": z.array(MedicineSchema).default([]),
    "Adjudication-Decision": AdjudicationDecisionSchema.default(
      AdjudicationDecisionSchema.options[0],
    ),
    "Image-Path": z.string(),
    startOver: z.boolean().default(true),
    status: PrescriptionStatusSchema.default(
      PrescriptionStatusSchema.options[0],
    ),
    agentError: z.union([z.string(), z.null()]).default(null),
  })
  .transform(async (obj) => {
    const prescriptionPath = await normalize(
      await join(obj["Image-Path"], ".."),
    );
    const name = await basename(prescriptionPath);

    return {
      ...obj,
      "Medicine-Details": obj["Medicine-Details"].map((medicine, i) => ({
        ...medicine,
        isReviewed: medicine.isReviewed || i === 0,
      })),
      name,
      title: `${obj["Patient-Details"].fullName()} (${name})`,
      path: prescriptionPath,
    };
  });

export type Prescription = Readonly<z.infer<typeof PrescriptionSchema>>;

/**
 * Retrieves the original extracted prescription from a given
 * {@link Prescription} object.
 *
 * @param prescription - The prescription to retrieve the extraction from.
 * @returns The extracted prescription as a {@link BasePrescription} object.
 */
export async function getExtraction(prescription: Prescription) {
  return BasePrescriptionSchema.omit({ PDF: true }).parse(
    JSON.parse(
      await FileSystem.readText(
        await join(prescription.path, PRESCRIPTION_EXTRACTED_FILE_NAME),
      ),
    ),
  );
}

/**
 * Saves the given prescription to disk.
 *
 * @param prescription - The prescription to save.
 */
export async function savePrescription(prescription: Prescription) {
  await FileSystem.writeText(
    await join(prescription.path, PRESCRIPTION_JSON_FILE_NAME),
    JSON.stringify(prescription, null, 2),
  );
}

/**
 * Deletes a prescription from storage.
 *
 * @param prescription - The prescription to be deleted.
 */
export async function deletePrescription(prescription: Prescription) {
  info(`Deleting prescription '${prescription.name}'`);
  await FileSystem.remove(prescription.path);
}

/**
 * Loads all prescriptions within the given work.
 *
 * @param workName - The name of the work to load prescriptions from.
 * @yields An async generator that yields each loaded prescription.
 */
export async function* loadPrescriptions(
  workName: string,
): AsyncGenerator<Prescription> {
  let prescriptionPaths: string[];
  try {
    prescriptionPaths = await invoke<string[]>("get_prescription_paths", {
      workPath: await getWorkPath(workName),
    });
  } catch (e) {
    throw new Error(
      `Failed to get prescription paths for work '${workName}': ${e}`,
    );
  }

  let i = 0;
  for (const path of prescriptionPaths) {
    const imagePath = await join(path, PRESCRIPTION_PDF_FILE_NAME);
    const filePath = await join(path, PRESCRIPTION_JSON_FILE_NAME);

    let json = {};
    if (await FileSystem.exists(filePath)) {
      json = JSON.parse(await FileSystem.readText(filePath));
    }

    let prescription = await PrescriptionSchema.parseAsync({
      ...json,
      "Image-Path": imagePath,
      "Adjudication-Decision": AdjudicationDecisionSchema.options[0],
    });

    try {
      prescription = await PrescriptionSchema.parseAsync({
        ...json,
        "Image-Path": imagePath,
      });
    } catch (e) {
      console.error(e);
      warn(
        `Parsing prescription '${prescription.name}' for work '${workName}' failed. Using default 'Adjudication-Decision' value.`,
      );
    }

    yield {
      ...prescription,
      status:
        i === 0 && prescription.status === "notReviewed"
          ? "reviewed"
          : prescription.status,
      "Medicine-Details": prescription["Medicine-Details"].map(
        (medicine, i) => ({
          ...medicine,
          isReviewed: medicine.isReviewed || i === 0,
        }),
      ),
    };
    i++;
  }
}

export interface loadWorksOptions {
  searchTerm?: string;
  sortBy?:
    | "name"
    | "numPrescriptions"
    | "numCompletedPrescriptions"
    | "timeUpdated";
  sortOrder?: "asc" | "desc";
}

export interface Work {
  name: string;
  numPrescriptions: number;
  numCompletedPrescriptions: number;
  timeUpdated: Date;
}

/**
 * Loads the names of all works in the storage directory.
 *
 * The returned work names can be filtered by a search term and sorted by
 * name, number of documents, number of completed documents, or time updated.
 *
 * @param searchTerm The search term to filter work names by.
 * @param sortBy The field to sort work names by. Defaults to "name".
 * @param sortOrder The order to sort work names in. Defaults to "asc".
 * @returns A promise that resolves to the list of work names.
 */
export async function loadWorks(options?: loadWorksOptions): Promise<Work[]> {
  try {
    return await invoke("load_works", {
      storagePath: await getStoragePath(),
      ...options,
    });
  } catch (e) {
    throw new Error(`Failed to load works: ${e}`);
  }
}

/**
 * Creates a new work in the storage.
 *
 * @param name - The name of the work to create.
 * @returns A promise that resolves to the created work.
 */
export async function createWork(name: string): Promise<Work> {
  await FileSystem.mkdir(await getWorkPath(name), true);

  return {
    name,
    numPrescriptions: 0,
    numCompletedPrescriptions: 0,
    timeUpdated: new Date(),
  };
}

/**
 * Archives a work by moving its directory to the "archive" directory.
 *
 * @param name - The name of the work to archive.
 * @returns A promise that resolves to void when the work has been archived.
 */
export async function archiveWork(name: string): Promise<void> {
  await FileSystem.copy(
    await getWorkPath(name),
    await normalize(await join(await getStoragePath(), "..", "archive", name)),
    true,
  );
}

export async function renameWork(name: string, newName: string): Promise<void> {
  info(`Renaming work '${name}' to '${newName}'`);
  await FileSystem.rename(await getWorkPath(name), await getWorkPath(newName));
}

/**
 * Deletes a work from the storage.
 *
 * @param name - The name of the work to delete.
 * @returns A promise that resolves when the work has been successfully deleted.
 */
export async function deleteWork(name: string): Promise<void> {
  info(`Deleting work '${name}'`);
  await FileSystem.remove(await getWorkPath(name));
}

/**
 * Clears the prescriptions of a work directory.
 *
 * @param name - The name of the work to clear.
 * @returns A promise that resolves when the work has been successfully cleared.
 */

export async function clearWork(name: string): Promise<void> {
  info(`Clearing work '${name}'`);
  const path = await getWorkPath(name);
  await FileSystem.remove(path);
  await FileSystem.mkdir(path, true);
}

/**
 * Retrieves the full path for a specific prescription within a work.
 *
 * @param workName - The name of the work containing the prescription.
 * @param prescriptionName - The name of the prescription.
 * @returns A promise that resolves to the full path of the prescription.
 */
export async function getPrescriptionPath(
  workName: string,
  prescriptionName: string,
) {
  return await join(await getStoragePath(), workName, prescriptionName);
}

/**
 * Retrieves the full path for a specific work by name.
 *
 * @param name - The name of the work.
 * @returns A promise that resolves to the full path of the work.
 */
export async function getWorkPath(name: string) {
  return await join(await getStoragePath(), name);
}

let storagePath: string | null = null;

export async function getStoragePath(): Promise<string> {
  if (storagePath === null) {
    storagePath = await join(await FileSystem.rootDir(), "storage");
    await FileSystem.mkdir(storagePath, true, true);
  }
  return storagePath;
}

export interface ExtractPrescriptionOptions {
  reExtract?: boolean;
}

/**
 * Extracts a prescription from a given image file using the extraction API.
 * The extracted prescription is saved to disk and a {@link Prescription}
 * object is returned.
 *
 * @param file - The image file to extract the prescription from.
 * @param workName - The name of the work to save the prescription under.
 * @param options - Options to customize the extraction behavior.
 * @throws {UnauthorizedError} If the extraction API is not available.
 * @throws {RateLimitError} If the rate limit for the extraction API has been
 *   exceeded.
 * @throws {NotAvailableError} If the extraction API is currently not
 *   available.
 * @returns The extracted prescription as a {@link Prescription} object.
 */
export async function extractPrescription(
  file: File,
  workName: string,
  options?: ExtractPrescriptionOptions,
): Promise<Prescription> {
  info(`Extracting prescription '${file.name}'`);

  // We need to import this module dynamically due to circular import
  const { useSettingsStore } = await import("@/store/settings-store");

  const { defaultValues } = useSettingsStore.getState();

  const { reExtract = false } = options ?? {};

  let newFile = file;
  if (reExtract) {
    newFile = new File([file], PRESCRIPTION_PDF_FILE_NAME, {
      type: "application/pdf",
    });
  }

  let rawPrescription: BasePrescription;
  try {
    rawPrescription = await extractRawPrescription(newFile);
  } catch (e) {
    if (e instanceof UnauthorizedError) {
      throw e;
    }

    rawPrescription = BasePrescriptionSchema.parse({});

    if (e instanceof NotAvailableError) {
      toast.error(
        "Our server is currently not available. Please try again later.",
      );
    } else if (e instanceof RateLimitError) {
      toast.error(
        "You have reached the maximum number of prescriptions per day. Please try again tomorrow.",
      );
    } else {
      toast.error(
        `Something went wrong while extracting prescription '${file.name}'. Please try again later.`,
      );
      error(`Prescription extraction failed for '${file.name}': ${e}`);
      console.error(e);
    }
  }
  const { PDF, ...rawPrescriptionWithoutPdf } = {
    ...rawPrescription,
  };

  let prescriptionPath = await getPrescriptionPath(workName, file.name);
  if (!reExtract && (await FileSystem.exists(prescriptionPath))) {
    prescriptionPath = await getUniquePath(prescriptionPath);
  }

  const imagePath = await join(prescriptionPath, PRESCRIPTION_PDF_FILE_NAME);

  if (!reExtract) {
    await FileSystem.mkdir(prescriptionPath, true, true);

    await FileSystem.writeBytes(
      await join(prescriptionPath, file.name),
      new Uint8Array(await file.arrayBuffer()),
    );

    await FileSystem.writeBytes(imagePath, await decodeBase64(PDF));
  }

  await FileSystem.writeText(
    await join(prescriptionPath, PRESCRIPTION_EXTRACTED_FILE_NAME),
    JSON.stringify(rawPrescriptionWithoutPdf, null, 2),
  );

  return PrescriptionSchema.parseAsync({
    ...rawPrescriptionWithoutPdf,
    "Image-Path": imagePath,
    "Medicine-Details": rawPrescriptionWithoutPdf["Medicine-Details"].map(
      (m, i) => ({
        ...m,
        "Rx-Status": defaultValues.medicineStatus,
        isReviewed: i === 0,
      }),
    ),
    "Adjudication-Decision": defaultValues.adjudicationDecision,
  });
}
