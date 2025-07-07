import * as FileSystem from "@/api/file-system";
import { basename, join, normalize } from "@tauri-apps/api/path";
import { invoke } from "@tauri-apps/api/core";
import { z } from "zod";

import {
  extractPrescription as extractRawPrescription,
  PatientSchema as BasePatientSchema,
  MedicineSchema as BaseMedicineSchema,
  DoctorSchema,
  PrescriptionSchema as BasePrescriptionSchema,
  type Prescription as BasePrescription,
} from "./extractor";
import { error, info } from "@tauri-apps/plugin-log";
import { NotAvailableError, RateLimitError, UnauthorizedError } from "./errors";
import { toast } from "sonner";

const PRESCRIPTION_PDF_FILE_NAME = "sample.pdf";

export type Doctor = Readonly<z.infer<typeof DoctorSchema>>;

export const PatientSchema = BasePatientSchema.transform((obj) => ({
  ...obj,
  fullName() {
    return `${obj["First-Name"]} ${obj["Last-Name"]}`.trim();
  },
}));

export type Patient = Readonly<z.infer<typeof PatientSchema>>;

export const MedicineNameTypeSchema = z.union([
  z.literal("Brand Name"),
  z.literal("Generic Name"),
]);

export type MedicineNameType = z.infer<typeof MedicineNameTypeSchema>;

export const MedicineStatusSchema = z.union([
  z.literal("Fill"),
  z.literal("Unfill"),
  z.literal("Not Disp"),
  z.literal("Stock Trans"),
]);

export type MedicineStatus = z.infer<typeof MedicineStatusSchema>;

export const MedicineSchema = BaseMedicineSchema.extend({
  nameType: MedicineNameTypeSchema.default(
    MedicineNameTypeSchema.options[0].value,
  ),
  "Rx-Status": MedicineStatusSchema.default(
    MedicineStatusSchema.options[0].value,
  ),
  Disp_In_Pack_Size: z.boolean().default(false),
  isSeen: z.boolean().default(false),
}).transform((obj) => {
  return {
    ...obj,
    Name: obj.nameType === "Brand Name" ? obj.BrandName : obj.GenericName,
  };
});

export type Medicine = Readonly<z.infer<typeof MedicineSchema>>;

export const AdjudicationDecisionSchema = z.union([
  z.literal("Ignore"),
  z.literal("Fill Later"),
  z.literal("Fill Now"),
  z.literal("Finalize Work Order"),
]);

export const PrescriptionStatusSchema = z.union([
  z.literal("notSeen"),
  z.literal("seen"),
  z.literal("failed"),
  z.literal("success"),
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
      AdjudicationDecisionSchema.options[0].value,
    ),
    "Image-Path": z.string(),
    startOver: z.boolean().default(true),
    status: PrescriptionStatusSchema.default(
      PrescriptionStatusSchema.options[0].value,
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
        isSeen: medicine.isSeen || i === 0,
      })),
      name,
      title: `${obj["Patient-Details"].fullName()} (${name})`,
      path: prescriptionPath,
    };
  });

export type Prescription = Readonly<z.infer<typeof PrescriptionSchema>>;

/**
 * Saves the given prescription to disk.
 *
 * @param prescription - The prescription to save.
 */
export async function savePrescription(prescription: Prescription) {
  info(`Saving prescription '${prescription.name}'`);
  // TODO: remove
  await new Promise((resolve) => setTimeout(resolve, 1000));

  await FileSystem.writeText(
    await join(prescription.path, "prescription.json"),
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
  let i = 0;
  for (const prescriptionDir of await FileSystem.listDir(
    await getWorkPath(workName),
  )) {
    const imagePath = await join(prescriptionDir, PRESCRIPTION_PDF_FILE_NAME);
    const filePath = await join(prescriptionDir, "prescription.json");

    let json = {};
    if (await FileSystem.exists(filePath)) {
      json = JSON.parse(await FileSystem.readText(filePath));
    }

    const prescription = await PrescriptionSchema.parseAsync(json);

    // TODO: remove
    await new Promise((resolve) => setTimeout(resolve, 1000));

    yield {
      ...prescription,
      "Image-Path": imagePath,
      status:
        i === 0 && prescription.status === "notSeen"
          ? "seen"
          : prescription.status,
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
  return invoke("load_works", {
    storagePath: await getStoragePath(),
    ...options,
  });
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
export async function extractPrescription(
  file: File,
  workName: string,
  options?: ExtractPrescriptionOptions,
): Promise<Prescription> {
  info(`Extracting prescription '${file.name}'`);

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
    "Medicine-Details": rawPrescription["Medicine-Details"].map((m, i) => ({
      ...m,
      isSeen: i === 0,
      nameType:
        m.GenericName && m.SubstitutionAllowed ? "Generic Name" : "Brand Name",
    })),
  };

  let prescriptionPath = await getPrescriptionPath(workName, file.name);
  if (!reExtract && (await FileSystem.exists(prescriptionPath))) {
    prescriptionPath = await invoke("get_unique_path", {
      path: prescriptionPath,
    });
  }

  const imagePath = await join(prescriptionPath, PRESCRIPTION_PDF_FILE_NAME);

  if (!reExtract) {
    await FileSystem.mkdir(prescriptionPath, true, true);

    await FileSystem.writeBytes(
      await join(prescriptionPath, file.name),
      new Uint8Array(await file.arrayBuffer()),
    );

    await FileSystem.writeText(
      await join(prescriptionPath, "extraction.json"),
      JSON.stringify(rawPrescriptionWithoutPdf, null, 2),
    );

    await FileSystem.writeBytes(
      imagePath,
      await invoke("decode_base64", { data: PDF }),
    );
  }

  return PrescriptionSchema.parseAsync({
    ...rawPrescription,
    "Image-Path": imagePath,
  });
}
