import {
  copyFile,
  exists as tauriExists,
  readFile,
  readTextFile,
  stat,
  readDir,
  mkdir as tauriMkdir,
  remove as tauriRemove,
  rename as tauriRename,
  writeFile,
} from "@tauri-apps/plugin-fs";
import {
  appDataDir,
  join,
  tempDir as tauriTempDir,
} from "@tauri-apps/api/path";
import { copyDirectory } from "./commands";
import { decrypt, encrypt, isEncrypted, toEncryptedPath } from "./crypto";

const DEFAULT_DATE = new Date(2000, 0, 1);

/**
 * Returns the root directory of the file system.
 * @returns The root directory.
 */
export async function rootDir(): Promise<string> {
  return await appDataDir();
}

/**
 * Reads a text file and returns its content as a string.
 * @param path - The path of the file to read.
 * @returns The content of the file.
 */
export async function readText(path: string): Promise<string> {
  if (!isEncrypted(path)) {
    return await readTextFile(path);
  }

  const decrypted = await decrypt(path);

  return new TextDecoder().decode(decrypted);
}

/**
 * Reads a file and returns its content as a Uint8Array.
 * @param path - The path of the file to read.
 * @returns The content of the file as a Uint8Array.
 */
export async function readBytes(path: string): Promise<Uint8Array> {
  if (!isEncrypted(path)) {
    return await readFile(path);
  }

  return await decrypt(path);
}

/**
 * Writes a string to a text file.
 * @param path - The path of the file to write.
 * @param text - The text to write to the file.
 */
export async function writeText(path: string, text: string): Promise<void> {
  const encrypted = await encrypt(new TextEncoder().encode(text));
  await writeFile(toEncryptedPath(path), encrypted);
}

/**
 * Writes bytes to a file.
 * @param path - The path of the file to write.
 * @param bytes - The bytes to write to the file.
 */
export async function writeBytes(
  path: string,
  bytes: Uint8Array,
): Promise<void> {
  const encrypted = await encrypt(bytes);
  await writeFile(toEncryptedPath(path), encrypted);
}

/**
 * Checks if a file exists.
 * @param path - The path of the file to check.
 * @returns true if the file exists, false otherwise.
 */
export async function exists(path: string): Promise<boolean> {
  return tauriExists(path);
}

/**
 * Checks if a path is a file.
 * @param path - The path to check.
 * @returns true if the path is a file, false otherwise.
 */
export async function isFile(path: string): Promise<boolean> {
  return (await stat(path)).isFile;
}

/**
 * Checks if a path is a directory.
 * @param path - The path to check.
 * @returns true if the path is a directory, false otherwise.
 */
export async function isDir(path: string): Promise<boolean> {
  return (await stat(path)).isDirectory;
}

/**
 * Lists the path to files and directories in a directory.
 * @param path - The path of the files and directory to list.
 * @returns An array of file and directory paths.
 */
export async function listDir(path: string): Promise<string[]> {
  if (!(await exists(path))) {
    return [];
  }

  const entries = await readDir(path);
  return Promise.all(entries.map((entry) => join(path, entry.name)));
}

/**
 * Creates a new directory.
 * @param path - The path of the directory to create.
 * @param parents - If true, create any missing parent directories. Defaults to true.
 * @param existOk - If true, do not throw an error if the directory already exists. Defaults to false.
 */
export async function mkdir(
  path: string,
  parents = true,
  existOk = false,
): Promise<void> {
  if (existOk && (await exists(path))) {
    return;
  }

  await tauriMkdir(path, {
    recursive: parents,
  });
}

/**
 * Deletes a file or directory.
 * @param path - The path of the file or directory to delete.
 */
export async function remove(path: string): Promise<void> {
  await tauriRemove(path, {
    recursive: true,
  });
}

/**
 * Gets the last modified time of a file or directory.
 * @param path - The path of the file or directory.
 * @returns A promise that resolves to the last modified time as a Date object.
 */
export async function timeUpdated(path: string): Promise<Date> {
  return (await stat(path)).mtime || DEFAULT_DATE;
}

/**
 * Gets the creation time of a file or directory.
 * @param path - The path of the file or directory.
 * @returns A promise that resolves to the creation time as a Date object.
 */
export async function timeCreated(path: string): Promise<Date> {
  return (await stat(path)).birthtime || DEFAULT_DATE;
}

/**
 * Checks if a directory is empty.
 * @param path - The path of the directory to check.
 * @returns true if the directory is empty, false otherwise.
 * @throws {Error} Throws if the path is not a directory.
 */
export async function isEmpty(path: string): Promise<boolean> {
  return (await readDir(path)).length === 0;
}

/**
 * Copies a directory.
 * @param src - The path of the directory to copy.
 * @param dst - The path of the directory to copy to.
 * @param existOk - If true, do not throw an error if the destination directory already exists. Defaults to false.
 */
export async function copy(
  src: string,
  dst: string,
  existOk = false,
): Promise<void> {
  if (!existOk && (await exists(dst))) {
    throw new Error(`Destination '${dst}' already exists`);
  }

  if ((await stat(src)).isDirectory) {
    await copyDirectory(src, dst);
  } else {
    await copyFile(src, dst);
  }
}

/**
 * Renames a file or directory.
 * @param src - The path of the file or directory to rename.
 * @param dst - The new path of the file or directory.
 */
export async function rename(src: string, dst: string): Promise<void> {
  await tauriRename(src, dst);
}

/**
 * Returns the path of the temporary directory.
 *
 * @returns A promise that resolves to the path of the temporary directory.
 */
export async function tempDir(): Promise<string> {
  return await tauriTempDir();
}
