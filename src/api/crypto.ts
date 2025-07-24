import { raiseForStatus } from ".";
import { readFile } from "@tauri-apps/plugin-fs";
import { fetch } from "@tauri-apps/plugin-http";

if (import.meta.env.VITE_EXTRACTOR_HOST === undefined) {
  throw new Error("Missing VITE_EXTRACTOR_HOST environment variable.");
}

export const ENCRYPTOR_HOST = new URL(import.meta.env.VITE_EXTRACTOR_HOST);

const ENCRYPTOR_URL = new URL("crypto/", ENCRYPTOR_HOST);
const ENCRYPTION_TIMEOUT_MS = 60_000;
const SUFFIX = ".enc";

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
  dataOrPath: Uint8Array | string,
): Promise<Uint8Array> {
  if (typeof dataOrPath === "string") {
    dataOrPath = await readFile(dataOrPath);
  }

  const formData = new FormData();
  formData.append(
    "file",
    new Blob([dataOrPath], { type: "application/octet-stream" }),
  );

  const response = await fetch(new URL("encrypt/", ENCRYPTOR_URL), {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(ENCRYPTION_TIMEOUT_MS),
  });

  raiseForStatus(response);

  return new Uint8Array(await response.arrayBuffer());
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
  dataOrPath: Uint8Array | string,
): Promise<Uint8Array> {
  if (typeof dataOrPath === "string") {
    dataOrPath = await readFile(toEncryptedPath(dataOrPath));
  }

  const formData = new FormData();
  formData.append(
    "file",
    new Blob([dataOrPath], { type: "application/octet-stream" }),
  );

  const response = await fetch(new URL("decrypt/", ENCRYPTOR_URL), {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(ENCRYPTION_TIMEOUT_MS),
  });

  raiseForStatus(response);

  return new Uint8Array(await response.arrayBuffer());
}
