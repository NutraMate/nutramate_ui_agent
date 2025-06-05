"use client";

import { join, extname, parse, normalize } from "node:path";
import { z } from "zod";
import {
  copy,
  exists,
  listDir,
  mkdir,
  readBytes,
  readText,
  remove,
  rootDir,
  timeCreated,
  timeUpdated,
  writeBytes,
  writeText,
} from "@/app/actions/rpc/file-system";
import { img2pdf } from "@/utils/image";
import { sort } from "@/utils";
import { extractPrescription } from "./extractor";
import yaml from "yaml";

const PRESCRIPTION_PDF_FILE_NAME = "sample.pdf";

const DEFAULT_DATE = new Date(2000, 0, 1);

/**
 * Returns the last part of the path.
 *
 * @param path - The path to return the last part of.
 * @returns The last part of the path.
 *
 * @example
 * basename("/foo/bar") // "bar"
 * basename("/foo/bar.txt") // "bar.txt"
 * basename("/foo/bar/baz") // "baz"
 */
function basename(path: string): string {
  const normalized = path.replace(/\\/g, "/");
  const parts = normalized.split("/");
  return parts[parts.length - 1];
}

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

abstract class BaseModel<S> {
  protected readonly _obj: S | null;
  protected readonly schema: z.ZodTypeAny | null;

  /**
   * Initializes a new instance of the `BaseModel` class.
   *
   * @param schema - The schema used to validate the input data
   * @param obj - The input data to be parsed into the model schema.
   *              This data should conform to the expected structure of `schema`.
   *              If not provided, the constructor will set `obj` to `null`.
   *
   * @throws {ZodError} Throws if the input data does not match the `schema`.
   */
  protected constructor(schema: z.ZodTypeAny, obj?: unknown) {
    this.schema = schema;

    if (obj === undefined) {
      this._obj = null;
      return;
    }

    this._obj = schema.parse(obj);
  }

  protected get obj(): S {
    if (this._obj === null) {
      throw new Error("Cannot get the object when the schema is not provided.");
    }
    return this._obj;
  }

  private create(obj: Partial<S>): this {
    return this.constructor(obj, this.schema);
  }

  /**
   * Creates a new instance of the model with the changes applied to the original prescription.
   *
   * @param changes - The changes to apply to the original prescription.
   * @returns A new instance of the model with the changes applied.
   */
  public replace(changes: Partial<S>): this {
    return this.constructor({ ...this.obj, ...changes });
  }

  /**
   * Creates a new instance of the model with the same data as the original instance.
   *
   * @returns A new instance of the model with the same data as the original instance.
   */
  public copy(): this {
    return this.create(this.obj);
  }

  /**
   * Converts the model instance to a JSON object.
   *
   * @returns The JSON representation of the model instance.
   */
  public async toJson(): Promise<Readonly<S>> {
    return this.obj;
  }
}

const DoctorSchema = z.object({
  Title: z.string().default(""),
  "First-Name": z.string().default(""),
  "Last-Name": z.string().default(""),
  Suffix: z.string().default(""),
  Phone: z.string().default(""),
  Fax: z.string().default(""),
  Address: z.string().default(""),
});

type DoctorSchemaType = z.infer<typeof DoctorSchema>;

export class Doctor extends BaseModel<DoctorSchemaType> {
  /**
   * Initializes a new instance of the `Doctor` class.
   *
   * @param obj - The input object to be parsed into the doctor schema.
   *                This data should conform to the expected structure of `DoctorSchema`.
   *
   * @throws {ZodError} Throws if the input object does not match the `DoctorSchema`.
   */
  constructor(obj: DoctorSchemaType) {
    super(DoctorSchema, obj);
  }

  get title() {
    return this.obj.Title;
  }

  get firstName() {
    return this.obj["First-Name"];
  }

  get lastName() {
    return this.obj["Last-Name"];
  }

  get fullName() {
    return `${this.title} ${this.firstName} ${this.lastName}`.trim();
  }

  get suffix() {
    return this.obj.Suffix;
  }

  get phone() {
    return this.obj.Phone;
  }

  get fax() {
    return this.obj.Fax;
  }

  get address() {
    return this.obj.Address;
  }
}

const PatientSchema = z.preprocess(
  removeEmptyFields,
  z.object({
    "First-Name": z.string().default(""),
    "Last-Name": z.string().default(""),
    Phone: z.string().default(""),
    Gender: z.string().default(""),
    DOB: z.coerce.date().default(DEFAULT_DATE),
    PHN: z.string().default(""),
    Address: z.string().default(""),
  }),
);

type PatientSchemaType = z.infer<typeof PatientSchema>;

export class Patient extends BaseModel<PatientSchemaType> {
  /**
   * Initializes a new instance of the `Patient` class.
   *
   * @param obj - The input obj to be parsed into the patient schema.
   *                This obj should conform to the expected structure of `PatientSchema`.
   *
   * @throws {ZodError} Throws if the input obj does not match the `PatientSchema`.
   */
  constructor(obj: PatientSchemaType) {
    super(PatientSchema, obj);
  }

  get firstName() {
    return this.obj["First-Name"];
  }

  get lastName() {
    return this.obj["Last-Name"];
  }

  get fullName() {
    return `${this.firstName} ${this.lastName}`.trim();
  }

  get phone() {
    return this.obj.Phone;
  }

  get gender() {
    return this.obj.Gender;
  }

  get dateOfBirth() {
    return this.obj.DOB;
  }

  get phn() {
    return this.obj.PHN;
  }

  get address() {
    return this.obj.Address;
  }
}

export const MedicineNameType = z.union([
  z.literal("Brand Name"),
  z.literal("Generic Name"),
]);

export const MedicineStatus = z.union([
  z.literal("Fill"),
  z.literal("Unfill"),
  z.literal("Not Disp"),
  z.literal("Stock Trans"),
]);

const MedicineSchema = z.preprocess(
  removeEmptyFields,
  z.object({
    BrandName: z.string().default(""),
    GenericName: z.string().default(""),
    NameType: MedicineNameType.default(MedicineNameType.options[0].value),
    SubstitutionAllowed: z.boolean().default(false),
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
    Disp_In_Pack_Size: z.boolean().default(false),
    "Rx-Status": MedicineStatus.default(MedicineStatus.options[0].value),
    isSeen: z.boolean().default(false),
  }),
);

type MedicineSchemaType = z.infer<typeof MedicineSchema>;

export class Medicine extends BaseModel<MedicineSchemaType> {
  /**
   * Initializes a new instance of the `Medicine` class.
   *
   * @param obj - The input obj to be parsed into the medicine schema.
   *                This obj should conform to the expected structure of `MedicineSchema`.
   *
   * @throws {ZodError} Throws if the input obj does not match the `MedicineSchema`.
   */
  constructor(obj: MedicineSchemaType) {
    super(MedicineSchema, obj);
  }

  get brandName() {
    return this.obj.BrandName;
  }

  get genericName() {
    return this.obj.GenericName;
  }

  get nameType() {
    return this.obj.NameType;
  }

  get name() {
    return this.nameType === "Brand Name" ? this.brandName : this.genericName;
  }

  get isSubstitutionAllowed() {
    return this.obj.SubstitutionAllowed;
  }

  get din() {
    return this.obj.DIN;
  }

  get packSize() {
    return this.obj.PackSize;
  }

  get strength() {
    return this.obj.Strength;
  }
  get form() {
    return this.obj.Form;
  }

  get quantity() {
    return this.obj.Quantity;
  }

  get refills() {
    return this.obj.Refills;
  }

  get days() {
    return this.obj.Days;
  }

  get route() {
    return this.obj.Route;
  }

  get isSpecialCase() {
    return this.obj.Special_Case;
  }

  get additionalAction() {
    return this.obj.Additional_Action;
  }

  get dispInPackSize() {
    return this.obj.Disp_In_Pack_Size;
  }

  get status() {
    return this.obj["Rx-Status"];
  }

  get isSeen() {
    return this.obj.isSeen;
  }

  public async toJson() {
    return { ...this.obj, Name: this.name };
  }
}

class BinaryFile {
  private _path: Promise<string>;
  private _prescription: Prescription;
  private _content: Buffer | null;

  private _name: Promise<string>;
  private _ext: Promise<string>;

  /**
   * Constructs a new BinaryFile object.
   * @param path - The path of the file. This should be a promise that resolves to the path.
   * @param prescription - The Prescription object that owns this BinaryFile.
   */
  constructor(path: Promise<string>, prescription: Prescription) {
    this._path = path;
    this._prescription = prescription;
    this._content = null;

    this._name = path.then((path) => basename(path));
    this._ext = path.then((path) => extname(path));
  }

  /**
   * The name of the binary file.
   *
   * @returns The name of the binary file.
   */
  public async name() {
    return this._name;
  }

  /**
   * The path of the binary file.
   *
   * @returns The path of the binary file as a promise that resolves to a string.
   */
  public async path() {
    return this._path;
  }

  /**
   * The Prescription object associated with the binary file.
   *
   * @returns The Prescription object associated with the binary file.
   */
  get prescription() {
    return this._prescription;
  }

  /**
   * Returns the content of the binary file as a Buffer.
   *
   * @returns The content of the binary file as a Buffer.
   */
  public async content(): Promise<Buffer> {
    if (this._content == null) {
      this._content = await readBytes(await this._path);
    }

    return this._content;
  }

  /**
   * The file extension of the binary file.
   *
   * @returns The file extension of the binary file as a promise that resolves to a string.
   */
  public async ext() {
    return this._ext;
  }

  /**
   * Saves the content of the binary file to the file system.
   */
  public async save() {
    await writeBytes(await this.path(), await this.content());
  }
}

export const AdjudicationDecision = z.union([
  z.literal("Ignore"),
  z.literal("Fill Later"),
  z.literal("Fill Now"),
  z.literal("Finalize Work Order"),
]);

const PrescriptionSchema = z.object({
  "Doctor-Details": DoctorSchema.default({}),
  "Patient-Details": PatientSchema.default({}),
  "Medicine-Details": z.array(MedicineSchema).default([]),
  "Prescription-Date": z.coerce.date().default(DEFAULT_DATE),
  "Start-Date": z.coerce.date().default(DEFAULT_DATE),
  "End-Date": z.coerce.date().default(DEFAULT_DATE),
  "Adjudication-Decision": AdjudicationDecision.default(
    AdjudicationDecision.options[0].value,
  ),
  startOver: z.boolean().default(true),
});

type PrescriptionSchemaType = z.infer<typeof PrescriptionSchema>;

export class Prescription extends BaseModel<PrescriptionSchemaType> {
  private _name: string;
  private _work: Work;

  private _doctor: Doctor | null;
  private _patient: Patient | null;
  private _medicines: Medicine[] | null;

  private _originalPrescription: BinaryFile | null;
  private _prescription: BinaryFile | null;

  private _isSeen: boolean;

  /**
   * Initializes a new instance of the `Prescription` class.
   *
   * @param name - The name of the prescription.
   * @param work - The work associated with the prescription.
   * @param obj - The input obj to be parsed into the schema. If not given, this Prescription will become a partial prescription, which doesn't allow using data getters.
   *
   * @throws {ZodError} Throws if the input data does not match the `PrescriptionSchema`.
   * @throws {Error} Throws if the name is empty.
   */
  constructor(name: string, work: Work, obj?: unknown) {
    super(PrescriptionSchema, obj);

    if (name.trim() === "") {
      throw new Error("Name cannot be empty.");
    }

    this._name = name;
    this._work = work;

    this._doctor = null;
    this._patient = null;
    this._medicines = null;

    this._originalPrescription = null;
    this._prescription = null;

    if (obj !== undefined) {
      this._doctor = new Doctor(this.obj["Doctor-Details"]);
      this._patient = new Patient(this.obj["Patient-Details"]);
      this._medicines = this.obj["Medicine-Details"].map(
        (medicine) => new Medicine(medicine),
      );
      this._originalPrescription = new BinaryFile(
        this.path().then((path) => join(path, this.name)),
        this,
      );
      this._prescription = new BinaryFile(
        this.path().then((path) => join(path, PRESCRIPTION_PDF_FILE_NAME)),
        this,
      );
    }

    this._isSeen = false;
  }

  get name() {
    return this._name;
  }

  get work() {
    return this._work;
  }

  get doctor(): Doctor {
    if (this._doctor === null) {
      throw new Error("Cannot call this method for a partial prescription.");
    }
    return this._doctor;
  }

  get patient(): Patient {
    if (this._patient === null) {
      throw new Error("Cannot call this method for a partial prescription.");
    }
    return this._patient;
  }

  get medicines(): Readonly<Medicine[]> {
    if (this._medicines === null) {
      throw new Error("Cannot call this method for a partial prescription.");
    }
    return this._medicines;
  }

  get prescriptionDate() {
    return this.obj["Prescription-Date"];
  }

  get startDate() {
    return this.obj["Start-Date"];
  }

  get endDate() {
    return this.obj["End-Date"];
  }

  get adjudicationDecision() {
    return this.obj["Adjudication-Decision"];
  }

  get isSeen() {
    return this._isSeen;
  }

  get originalPrescription(): BinaryFile {
    if (this._originalPrescription === null) {
      throw new Error("Cannot call this method for a partial prescription.");
    }
    return this._originalPrescription;
  }

  get prescription(): BinaryFile {
    if (this._prescription === null) {
      throw new Error("Cannot call this method for a partial prescription.");
    }
    return this._prescription;
  }

  public async path() {
    return join(await this._work.path(), this.name);
  }

  /**
   * Gets the last modified time of the prescription.
   * @returns A promise that resolves to the last modified time as a Date object.
   */
  public async updatedAt() {
    return await timeUpdated(await this.path());
  }

  /**
   * Check if the prescription is sent to Kroll
   * @returns A promise that resolves to true if the prescription is sent to Kroll
   */
  public async isSent() {
    return await exists(
      join(await this.path(), await this.automationProgressPath()),
    );
  }

  /**
   * Checks if the prescription has been sent successfully to Kroll.
   *
   * @returns A promise that resolves to true if the prescription is sent successfully, false otherwise.
   */

  public async isSentSuccessfully(): Promise<boolean> {
    if (!(await this.isSent())) {
      return false;
    }

    return yaml.parse(await readText(await this.automationProgressPath()))
      .doc_status;
  }

  /**
   * Checks if the prescription is sent to Kroll but the automation was unsuccessful.
   *
   * @returns A promise that resolves to true if the prescription is sent to Kroll but the automation was unsuccessful, false otherwise.
   */
  public async isSentUnsuccessfully(): Promise<boolean> {
    return (await this.isSent()) && !(await this.isSentSuccessfully());
  }

  /**
   * Gets the path of the automation progress file.
   * @returns A promise that resolves to the path of the automation progress file.
   */
  public async automationProgressPath() {
    return join(await this.path(), "automation_flow_config.yml");
  }

  /**
   * Re-extracts the prescription from the original prescription image.
   *
   * @returns A promise that resolves to a new `Prescription` instance containing the re-extracted prescription.
   */
  public async reExtract() {
    return Prescription.extract(
      await this.originalPrescription.content(),
      this.name,
      this._work,
      true,
    );
  }

  /**
   * Saves the prescription to the file system.
   *
   * @returns A promise that resolves to this `Prescription` instance for chaining.
   */
  public async save() {
    await writeText(
      await this.path(),
      JSON.stringify(await this.toJson(), null, 2),
    );

    return this;
  }

  /**
   * Checks if a prescription exists in the database
   * @param name - The name of the prescription file to check.
   * @param work - The name of the work containing the prescription
   * @returns A promise that resolves to true if the prescription exists, false otherwise.
   */
  public static async has(name: string, work: string) {
    return exists(join(await getStoragePath(), work, name));
  }

  /**
   * Extracts prescription from a prescription image buffer and creates a new `Prescription` instance.
   *
   * If a file with the given name already exists in the specified work directory,
   * a numeric suffix is appended to the name to ensure uniqueness.
   *
   * @param buffer - The image buffer from which to extract prescription prescription.
   * @param name - The desired name for the prescription file.
   * @param work - The work context in which this prescription belongs.
   * @param overwrite - Whether to overwrite an existing file with the same name. Defaults to false.
   * @returns A promise that resolves to a `Prescription` instance containing the extracted prescription.
   */
  public static async extract(
    buffer: Buffer,
    name: string,
    work: Work,
    overwrite = false,
  ) {
    let newName = name;
    let suffix = 1;
    while (!overwrite && (await Prescription.has(name, work.name))) {
      const path = parse(name);
      newName = `${path.name}_${suffix}${path.ext}`;
      suffix++;
    }

    const json = await extractPrescription(buffer);

    const pdf =
      typeof json.PDF === "string"
        ? Buffer.from(json.PDF, "base64")
        : await img2pdf(buffer);

    await writeBytes(join(await getStoragePath(), work.name, newName), pdf);

    return new Prescription(newName, work, json);
  }

  public async toJson() {
    return { ...this.obj, "Image-Path": await this.prescription.path() };
  }
}

export class Work {
  private _name: string;
  private _prescriptions: Prescription[];

  /**
   * Initializes a new instance of the `Work` class.
   *
   * @param name - The name of the work.
   */
  constructor(name: string) {
    this._prescriptions = [];
    this._name = name;
  }

  /**
   * Gets the name of the work.
   *
   * @returns The name of the work.
   */
  get name() {
    return this._name;
  }

  /**
   * Gets the list of prescription for the work.
   *
   * @returns The list of prescription for the work.
   */
  get prescriptions(): Readonly<Iterable<Prescription>> {
    return this._prescriptions;
  }

  /**
   * Retrieves the path of the work.
   *
   * @returns A promise that resolves to the path of the work.
   */
  public async path() {
    return join(await getStoragePath(), this.name);
  }

  /**
   * Retrieves the most recent update time from all associated prescription.
   *
   * Iterates through the list of prescription associated with this work to find
   * the latest updated time.
   *
   * @returns A promise that resolves to the latest update time as a Date object.
   */

  public async updatedAt() {
    let latest = (await timeCreated(await this.path())).getTime();
    for (const prescription of this._prescriptions) {
      latest = Math.max(latest, (await prescription.updatedAt()).getTime());
    }
    return new Date(latest);
  }

  /**
   * Saves the work and its associated prescription to the file system.
   *
   * @returns A promise that resolves to this instance of the `Work` class for chaining.
   */
  public async save() {
    await mkdir(await this.path(), true, true);
    for (const prescription of this.prescriptions) {
      await prescription.save();
    }

    return this;
  }

  public async delete() {
    await remove(await this.path());
  }

  public async archive() {
    copy(
      await this.path(),
      normalize(join(await getStoragePath(), "..", "archive", this.name)),
    );
  }

  /**
   * Checks if a work exists.
   * @param name - The name of the work to check.
   * @returns A promise that resolves to true if the work exists, false otherwise.
   */
  public static async has(name: string): Promise<boolean> {
    return exists(join(await getStoragePath(), name));
  }

  /**
   * Loads a work from the storage.
   * @param name - The name of the work to load.
   * @returns A promise that resolves to the loaded work.
   * @throws {Error} If the prescription directory is invalid.
   */
  public static async load(name: string): Promise<Work> {
    const work = new Work(name);
    const path = join(await getStoragePath(), name);
    const prescriptions: Prescription[] = [];

    for (const prescriptionDir of await sort(await listDir(path), async (dir) =>
      (await timeCreated(dir)).getTime(),
    )) {
      const prescriptionName = basename(prescriptionDir);

      let json: object;
      try {
        json = JSON.parse(
          await readText(join(prescriptionDir, "prescription.json")),
        );
      } catch {
        json = {};
      }

      if (!(await exists(join(prescriptionDir, PRESCRIPTION_PDF_FILE_NAME)))) {
        if (!(await exists(join(prescriptionDir, prescriptionName)))) {
          await remove(prescriptionDir);
          continue;
        }

        const imageBuffer = await readBytes(
          join(prescriptionDir, prescriptionName),
        );
        const pdfBuffer = await img2pdf(imageBuffer);
        await writeBytes(
          join(prescriptionDir, PRESCRIPTION_PDF_FILE_NAME),
          pdfBuffer,
        );
      }

      const prescription = new Prescription(prescriptionName, work, json);
      prescriptions.push(prescription);
    }

    work._prescriptions = prescriptions;

    return work;
  }

  /**
   * Load a work from the storage. Each partial prescription won't contain data and calling associated methods will throw an error.
   * This method is useful to create a work to merely access its metadata.
   * @param name - The name of the work
   * @returns A promise that resolves to the loaded work
   */
  public static async loadWithPartialPrescriptions(
    name: string,
  ): Promise<Work> {
    const work = new Work(name);
    const path = join(await getStoragePath(), name);
    const prescriptions: Prescription[] = [];

    for (const prescriptionDir of await listDir(path)) {
      const prescriptionName = basename(prescriptionDir);

      const prescription = new Prescription(prescriptionName, work);
      prescriptions.push(prescription);
    }

    work._prescriptions = prescriptions;

    return work;
  }

  /**
   * Creates a new work in the storage.
   *
   * @param name - The name of the work to create.
   * @returns A promise that resolves to the created work.
   */
  public static async create(name: string) {
    const work = new Work(name);
    await mkdir(await work.path(), true, true);
    return work;
  }
}

/**
 * Loads all works from the storage.
 *
 * @returns A promise that resolves to an iterable of loaded works.
 */
export async function loadWorks(): Promise<Iterable<Work>> {
  const workContainer = [];
  for (const workDir of await listDir(await getStoragePath())) {
    const workName = basename(workDir);
    workContainer.push(await Work.loadWithPartialPrescriptions(workName));
  }
  return workContainer;
}

const getStoragePath = (() => {
  let path: string | null = null;

  return async () => {
    if (path === null) {
      path = join(await rootDir(), "storage");
      await mkdir(path, true, true);
    }
    return path;
  };
})();
