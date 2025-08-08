import { authFetch, raiseForStatus } from ".";
import { readFile } from "@tauri-apps/plugin-fs";
import { VITE_CRYPTO_HOST } from "@/utils/env";
import { z } from "zod";
import { decodeBase64 } from "./commands";
import { APIError } from "./errors";

export const CRYPTO_HOST = new URL(VITE_CRYPTO_HOST);

const CRYPTO_URL = new URL("api/cryptographic/", CRYPTO_HOST);
const CRYPTO_TIMEOUT_MS = 60_000;
const SUFFIX = ".enc";

const EncryptionSchema = z.array(
  z.object({
    filename: z.string(),
    encrypted: z.string(),
  }),
);

const DecryptionSchema = z.array(
  z.object({
    filename: z.string(),
    decrypted: z.string().optional(),
    error: z.string().optional(),
  }),
);

/**
 * Adds the encryption suffix to the file name if not present.
 *
 * @param path The path of the file to encrypt.
 * @returns The path with the encryption suffix added if it did not exist, or the
 * original path if the suffix was already present.
 */
export function toEncryptedPath(path: string) {
  if (path.endsWith(SUFFIX)) {
    return path;
  }

  return `${path}${SUFFIX}`;
}

/**
 * Removes the encryption suffix from the file name if present.
 *
 * @param path The path of the file to decrypt.
 * @returns The path with the encryption suffix removed if it was present, or the
 * original path if the suffix was not present.
 */
export function fromEncryptedPath(path: string) {
  if (!path.endsWith(SUFFIX)) {
    return path;
  }

  return path.slice(0, -SUFFIX.length);
}

/**
 * Checks if a file path is encrypted by examining its suffix.
 *
 * @param path - The path of the file to check.
 * @returns true if the file path ends with the encryption suffix, false otherwise.
 */
export function isEncrypted(path: string) {
  return path.endsWith(SUFFIX);
}

/**
 * Encrypts a given data using the server's encryption API.
 *
 * The data can be either a string path to a file or a Uint8Array.
 *
 * @param dataOrPath The data to encrypt or the path of the file to encrypt.
 * @returns A promise that resolves to the encrypted data as a Uint8Array.
 * @throws {NotAvailableError} If the encryption API is not available.
 */
export async function encrypt(
  dataOrPath: Uint8Array<ArrayBuffer> | string,
): Promise<Uint8Array<ArrayBuffer>> {
  if (typeof dataOrPath === "string") {
    dataOrPath = (await readFile(dataOrPath)) as Uint8Array<ArrayBuffer>;
  }

  const formData = new FormData();
  formData.append(
    "files",
    new Blob([dataOrPath], { type: "application/octet-stream" }),
  );

  const response = await authFetch(new URL("files-encryption/", CRYPTO_URL), {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(CRYPTO_TIMEOUT_MS),
  });

  raiseForStatus(response);

  const json = EncryptionSchema.parse(await response.json());
  const { encrypted } = json[0];

  return new Uint8Array(await decodeBase64(encrypted));
}

/**
 * Decrypts a given data using the server's decryption API.
 *
 * The data can be either a string path to a file or a Uint8Array.
 *
 * @param dataOrPath - The data to decrypt or the path of the file to decrypt.
 * @returns A promise that resolves to the decrypted data as a Uint8Array.
 * @throws {NotAvailableError} If the decryption API is not available.
 */
export async function decrypt(
  dataOrPath: Uint8Array<ArrayBuffer> | string,
): Promise<Uint8Array<ArrayBuffer>> {
  if (typeof dataOrPath === "string") {
    dataOrPath = (await readFile(
      toEncryptedPath(dataOrPath),
    )) as Uint8Array<ArrayBuffer>;
  }

  const formData = new FormData();
  formData.append(
    "files",
    new Blob([dataOrPath], { type: "application/octet-stream" }),
  );

  const response = await authFetch(new URL("files-decryption/", CRYPTO_URL), {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(CRYPTO_TIMEOUT_MS),
  });

  raiseForStatus(response);

  const json = DecryptionSchema.parse(await response.json());
  const { decrypted, error } = json[0];
  if (error) {
    throw new APIError(error);
  }

  if (decrypted === undefined) {
    throw new APIError("Key 'decrypted' not found in the response");
  }

  return new Uint8Array(await decodeBase64(decrypted));
}
