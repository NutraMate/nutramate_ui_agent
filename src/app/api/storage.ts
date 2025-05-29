import { join } from "node:path";
import { z } from "zod";
import {
  exists,
  listDir,
  mkdir,
  readBytes,
  readText,
  remove,
  rootDir,
  size,
  writeText,
} from "./rpc/file-system";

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

abstract class Replaceable<T> {
  protected constructor(protected obj: T) {}

  protected abstract create(obj: T): this;

  /**
   * Creates a new instance of the model with the changes applied to the original data.
   *
   * @param changes - The changes to apply to the original data.
   * @returns A new instance of the model with the changes applied.
   */
  public replace(changes: Partial<T>): this {
    return this.create({ ...this.obj, ...changes });
  }

  /**
   * Creates a new instance of the model with the same data as the original instance.
   *
   * @returns A new instance of the model with the same data as the original instance.
   */
  public copy(): this {
    return this.create(this.obj);
  }
}

abstract class BaseModel<S> extends Replaceable<S> {
  private readonly schema: z.ZodTypeAny;

  /**
   * Initializes a new instance of the `BaseModel` class.
   *
   * @param obj - The input data to be parsed into the model schema.
   *                This data should conform to the expected structure of `schema`.
   *
   * @throws {ZodError} Throws if the input data does not match the `schema`.
   */
  protected constructor(obj: unknown, schema: z.ZodTypeAny) {
    super(schema.parse(obj));
    this.schema = schema;
  }

  protected create(obj: Partial<S>): this {
    return this.constructor(obj, this.schema);
  }

  /**
   * Converts the model instance to a JSON object.
   *
   * @returns The JSON representation of the model instance.
   */
  public abstract toJson(): Readonly<S>;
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
    super(obj, DoctorSchema);
  }

  get title() {
    return this.obj.Title;
  }

  set title(value: string) {
    this.obj.Title = value;
  }

  get firstName() {
    return this.obj["First-Name"];
  }

  set firstName(value: string) {
    this.obj["First-Name"] = value;
  }

  get lastName() {
    return this.obj["Last-Name"];
  }

  set lastName(value: string) {
    this.obj["Last-Name"] = value;
  }

  get fullName() {
    return `${this.title} ${this.firstName} ${this.lastName}`.trim();
  }

  get suffix() {
    return this.obj.Suffix;
  }

  set suffix(value: string) {
    this.obj.Suffix = value;
  }

  get phone() {
    return this.obj.Phone;
  }

  set phone(value: string) {
    this.obj.Phone = value;
  }

  get fax() {
    return this.obj.Fax;
  }

  set fax(value: string) {
    this.obj.Fax = value;
  }

  get address() {
    return this.obj.Address;
  }

  set address(value: string) {
    this.obj.Address = value;
  }

  public toJson() {
    return this.obj;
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
    super(obj, PatientSchema);
  }

  get firstName() {
    return this.obj["First-Name"];
  }

  set firstName(value: string) {
    this.obj["First-Name"] = value;
  }

  get lastName() {
    return this.obj["Last-Name"];
  }

  set lastName(value: string) {
    this.obj["Last-Name"] = value;
  }

  get fullName() {
    return `${this.firstName} ${this.lastName}`.trim();
  }

  get phone() {
    return this.obj.Phone;
  }

  set phone(value: string) {
    this.obj.Phone = value;
  }

  get gender() {
    return this.obj.Gender;
  }

  set gender(value: string) {
    this.obj.Gender = value;
  }

  get dateOfBirth() {
    return this.obj.DOB;
  }

  set dateOfBirth(value: Date) {
    this.obj.DOB = value;
  }

  get phn() {
    return this.obj.PHN;
  }

  set phn(value: string) {
    this.obj.PHN = value;
  }

  get address() {
    return this.obj.Address;
  }

  set address(value: string) {
    this.obj.Address = value;
  }

  public toJson() {
    return this.obj;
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
  private _isDeleted: boolean;

  /**
   * Initializes a new instance of the `Medicine` class.
   *
   * @param obj - The input obj to be parsed into the medicine schema.
   *                This obj should conform to the expected structure of `MedicineSchema`.
   *
   * @throws {ZodError} Throws if the input obj does not match the `MedicineSchema`.
   */

  constructor(obj: MedicineSchemaType) {
    super(obj, MedicineSchema);

    this._isDeleted = false;
  }

  /**
   * Whether the medicine is marked as deleted.
   *
   * This property is used to keep track of whether the medicine is deleted in the UI,
   * but the data is not actually deleted from the database.
   *
   * Changing the value of this property does not affect the actual data in the database.
   */
  get isDeleted() {
    return this._isDeleted;
  }

  /**
   * Sets whether the medicine is marked as deleted.
   *
   * This property is used to keep track of whether the medicine is deleted in the UI,
   * but the data is not actually deleted from the database.
   *
   * Changing the value of this property does not affect the actual data in the database.
   *
   * @param value - Whether the medicine should be marked as deleted.
   */
  set isDeleted(value: boolean) {
    this._isDeleted = value;
  }

  get brandName() {
    return this.obj.BrandName;
  }

  set brandName(value: string) {
    this.obj.BrandName = value;
  }

  get genericName() {
    return this.obj.GenericName;
  }

  set genericName(value: string) {
    this.obj.GenericName = value;
  }

  get nameType() {
    return this.obj.NameType;
  }

  set nameType(value: z.infer<typeof MedicineNameType>) {
    this.obj.NameType = value;
  }

  get name() {
    return this.nameType === "Brand Name" ? this.brandName : this.genericName;
  }

  get isSubstitutionAllowed() {
    return this.obj.SubstitutionAllowed;
  }

  set isSubstitutionAllowed(value: boolean) {
    this.obj.SubstitutionAllowed = value;
  }

  get din() {
    return this.obj.DIN;
  }

  set din(value: string) {
    this.obj.DIN = value;
  }

  get packSize() {
    return this.obj.PackSize;
  }

  set packSize(value: string) {
    this.obj.PackSize = value;
  }

  get strength() {
    return this.obj.Strength;
  }

  set strength(value: string) {
    this.obj.Strength = value;
  }

  get form() {
    return this.obj.Form;
  }

  set form(value: string) {
    this.obj.Form = value;
  }

  get quantity() {
    return this.obj.Quantity;
  }

  set quantity(value: number) {
    this.obj.Quantity = value;
  }

  get refills() {
    return this.obj.Refills;
  }

  set refills(value: number) {
    this.obj.Refills = value;
  }

  get days() {
    return this.obj.Days;
  }

  set days(value: number) {
    this.obj.Days = value;
  }

  get route() {
    return this.obj.Route;
  }

  set route(value: string) {
    this.obj.Route = value;
  }

  get isSpecialCase() {
    return this.obj.Special_Case;
  }

  set isSpecialCase(value: boolean) {
    this.obj.Special_Case = value;
  }

  get additionalAction() {
    return this.obj.Additional_Action;
  }

  set additionalAction(value: string) {
    this.obj.Additional_Action = value;
  }

  get dispInPackSize() {
    return this.obj.Disp_In_Pack_Size;
  }

  set dispInPackSize(value: boolean) {
    this.obj.Disp_In_Pack_Size = value;
  }

  get status() {
    return this.obj["Rx-Status"];
  }

  set status(value: z.infer<typeof MedicineStatus>) {
    this.obj["Rx-Status"] = value;
  }

  get isSeen() {
    return this.obj.isSeen;
  }

  set isSeen(value: boolean) {
    this.obj.isSeen = value;
  }

  public toJson() {
    return { ...this.obj, Name: this.name };
  }
}

interface _File {
  path: Promise<string> | string;
  data: Data;
}

class File extends Replaceable<_File> {
  private _path: Promise<string> | string;
  private _content: Buffer | null;

  private _name: string;
  private _type: string;

  constructor(obj: _File) {
    super(obj);

    this._path = this.obj.path;
    this._content = null;

    this._name = this.name;
    this._type = this.name.split(".").pop() ?? "";
  }

  create(obj: _File) {
    return this.constructor(obj);
  }

  /**
   * The name of the file.
   *
   * @returns The name of the file.
   */
  get name() {
    return this._name;
  }

  public async path() {
    return this._path;
  }

  /**
   * Returns the content of the file as a Buffer.
   *
   * If the content is a Buffer, it is returned directly.
   * If the content is a string, it is assumed to be a path to a file and the
   * content of the file is read and returned as a Buffer.
   *
   * @returns The content of the file as a Buffer.
   */
  async content(): Promise<Buffer> {
    if (this._content == null) {
      this._content = await readBytes(await this._path);
    }

    return this._content;
  }

  /**
   * The type of the file.
   *
   * @returns The type of the file.
   */
  get type() {
    return this._type;
  }
}

export const AdjudicationDecision = z.union([
  z.literal("Ignore"),
  z.literal("Fill Later"),
  z.literal("Fill Now"),
  z.literal("Finalize Work Order"),
]);

const DataSchema = z.object({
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

type DataSchemaType = z.infer<typeof DataSchema>;

export class Data extends BaseModel<DataSchemaType> {
  private _name: string;
  private work: Work;

  private _doctor: Doctor;
  private _patient: Patient;
  private _medicines: Medicine[];

  private _originalPrescription: File;
  private _prescription: File;

  private _isSeen: boolean;

  /**
   * Initializes a new instance of the `Data` class.
   *
   * @param name - The name of the data.
   * @param obj - The input obj to be parsed into the schema.
   * @param work - The work associated with the data.
   *
   * @throws {ZodError} Throws if the input data does not match the `DataSchema`.
   * @throws {Error} Throws if the name is empty.
   */
  constructor(name: string, obj: unknown, work: Work) {
    super(obj, DataSchema);

    if (name.trim() === "") {
      throw new Error("Name cannot be empty.");
    }

    this._name = name;
    this.work = work;

    this._doctor = new Doctor(this.obj["Doctor-Details"]);
    this._patient = new Patient(this.obj["Patient-Details"]);
    this._medicines = this.obj["Medicine-Details"].map(
      (medicine) => new Medicine(medicine),
    );

    this._originalPrescription = new File({
      path: this.path().then((path) => join(path, this.name)),
      data: this,
    });
    this._prescription = new File({
      path: this.path().then((path) => join(path, "sample.pdf")),
      data: this,
    });

    this._isSeen = false;
  }

  public async path() {
    return join(await this.work.path(), this.name);
  }

  get name() {
    return this._name;
  }

  get doctor() {
    return this._doctor;
  }

  get patient() {
    return this._patient;
  }

  get medicines() {
    return this._medicines as Readonly<Medicine[]>;
  }

  get prescriptionDate() {
    return this.obj["Prescription-Date"];
  }

  set prescriptionDate(value: Date) {
    this.obj["Prescription-Date"] = value;
  }

  get startDate() {
    return this.obj["Start-Date"];
  }

  set startDate(value: Date) {
    this.obj["Start-Date"] = value;
  }

  get endDate() {
    return this.obj["End-Date"];
  }

  set endDate(value: Date) {
    this.obj["End-Date"] = value;
  }

  get adjudicationDecision() {
    return this.obj["Adjudication-Decision"];
  }

  set adjudicationDecision(value: z.infer<typeof AdjudicationDecision>) {
    this.obj["Adjudication-Decision"] = value;
  }

  get isSeen() {
    return this._isSeen;
  }

  set isSeen(value: boolean) {
    this._isSeen = value;
  }

  get originalPrescription() {
    return this._originalPrescription;
  }

  get prescription() {
    return this._prescription;
  }

  /**
   * Gets the path of the automation progress file.
   * @returns A promise that resolves to the path of the automation progress file.
   */
  public async automationProgressPath() {
    return join(await this.path(), "automation_flow_config.yml");
  }

  public toJson() {
    return { ...this.obj, "Image-Path": this.prescription.path };
  }

  /**
   * Saves the data to the file system.
   *
   * @remarks
   * The data is saved to a file with the same name as the data instance.
   * The file is saved in the same directory as the work associated with the data.
   */
  public async save() {
    await writeText(await this.path(), JSON.stringify(this.toJson(), null, 2));
  }

  /**
   * Checks if a data file exists within a specified work.
   * @param name - The name of the data file to check.
   * @param work - The name of the work containing the data file.
   * @returns A promise that resolves to true if the data file exists, false otherwise.
   */
  public static async has(name: string, work: string) {
    return exists(join(await Work.getStoragePath(), work, name));
  }
}

export class Work {
  private static storagePath: string | null = null;

  private _name: string;
  private _data: Data[];

  /**
   * Initializes a new instance of the `Work` class.
   *
   * @param name - The name of the work.
   */
  constructor(name: string) {
    this._name = name;
    this._data = [];
  }

  /**
   * Retrieves the storage path for the work.
   *
   * @returns A promise that resolves to the storage path.
   *          Caches the path for subsequent calls.
   */
  public static async getStoragePath() {
    if (Work.storagePath === null) {
      Work.storagePath = await getStoragePath();
    }
    return Work.storagePath;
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
   * Gets the list of data for the work.
   *
   * @returns The list of data for the work.
   * @readonly
   */
  get data(): Readonly<Data[]> {
    return this._data;
  }

  set data(data: Data[]) {
    this._data = data;
  }

  /**
   * Retrieves the path of the work.
   *
   * @returns A promise that resolves to the path of the work.
   */
  public async path() {
    return join(await Work.getStoragePath(), this.name);
  }

  /**
   * Saves the work and its associated data to the file system.
   *
   * @remarks
   * Ensures that the work directory is created and then iterates over the associated
   * data items, calling their save method to persist each one.
   */
  public async save() {
    await mkdir(await this.path(), true, true);
    for (const data of this.data) {
      await data.save();
    }
  }

  /**
   * Deletes the work and its associated data from the file system.
   *
   * @remarks
   * Removes the work directory and all of its contents.
   */
  public async delete() {
    await remove(await this.path());
  }

  /**
   * Checks if a work exists.
   * @param name - The name of the work to check.
   * @returns A promise that resolves to true if the work exists, false otherwise.
   */
  public static async has(name: string): Promise<boolean> {
    return exists(join(await Work.getStoragePath(), name));
  }

  /**
   * Loads a work from the storage.
   * @param name - The name of the work to load.
   * @returns A promise that resolves to the loaded work.
   * @throws {Error} If the data directory is invalid.
   */
  public static async load(name: string): Promise<Work> {
    const work = new Work(name);
    const path = join(await Work.getStoragePath(), name);
    const dataArray = [];

    // TODO: sort listDir by time created

    for (const dataDir of await listDir(path)) {
      const dataName = dataDir.split("/").pop();
      if (dataName === undefined) {
        throw new Error("Invalid data directory.");
      }
      const data = new Data(
        dataName,
        JSON.parse(await readText(join(path, dataDir))),
        work,
      );
      dataArray.push(data);
    }

    work.data = dataArray;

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
 * @returns A promise that resolves to an array of all loaded works.
 */
export async function load(): Promise<Work[]> {
  const workArray = [];
  for (const workDir of await listDir(await getStoragePath())) {
    const workName = workDir.split("/").pop();
    if (workName === undefined) {
      throw new Error("Invalid work directory.");
    }

    workArray.push(await Work.load(workName));
  }
  return workArray;
}

/**
 * Retrieves the storage path for the application.
 *
 * @returns The absolute path to the storage directory, which is located
 *          in the current working directory.
 */
export async function getStoragePath() {
  return join(await rootDir(), "storage");
}
