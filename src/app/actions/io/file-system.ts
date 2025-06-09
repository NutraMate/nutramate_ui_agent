"use server";

import {
  readFile,
  writeFile,
  stat,
  readdir,
  mkdir as fsMkdir,
  rm,
  cp,
  access,
  rename as fsRename,
} from "node:fs/promises";
import { join } from "node:path";

/**
 * Returns the root directory of the file system.
 * @returns The root directory.
 */
export async function rootDir(): Promise<string> {
  return process.cwd();
}

/**
 * Reads a text file and returns its content as a string.
 * @param path - The path of the file to read.
 * @returns The content of the file.
 */
export async function readText(path: string): Promise<string> {
  return readFile(path, "utf-8");
}

/**
 * Reads a file and returns its content as a Buffer.
 * @param path - The path of the file to read.
 * @returns The content of the file as a Buffer.
 */

export async function readBytes(path: string): Promise<Buffer> {
  return readFile(path);
}

/**
 * Writes a string to a text file.
 * @param path - The path of the file to write.
 * @param text - The text to write to the file.
 */
export async function writeText(path: string, text: string): Promise<void> {
  await writeFile(path, text);
}

/**
 * Writes a Buffer to a file.
 * @param path - The path of the file to write.
 * @param bytes - The Buffer to write to the file.
 */
export async function writeBytes(path: string, bytes: Buffer): Promise<void> {
  await writeFile(path, bytes);
}

/**
 * Checks if a file exists.
 * @param path - The path of the file to check.
 * @returns true if the file exists, false otherwise.
 */
export async function exists(path: string): Promise<boolean> {
  try {
    await access(path);
    return true;
  } catch {
    return false;
  }
}

/**
 * Checks if a path is a file.
 * @param path - The path to check.
 * @returns true if the path is a file, false otherwise.
 */
export async function isFile(path: string): Promise<boolean> {
  return (await stat(path)).isFile();
}

/**
 * Checks if a path is a directory.
 * @param path - The path to check.
 * @returns true if the path is a directory, false otherwise.
 */
export async function isDir(path: string): Promise<boolean> {
  return (await stat(path)).isDirectory();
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
  return (await readdir(path)).map((name) => join(path, name));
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
  try {
    await fsMkdir(path, { recursive: parents });
  } catch (err: unknown) {
    const error = err as NodeJS.ErrnoException;

    if (!existOk || error.code !== "EEXIST") {
      throw error;
    }
  }
}

/**
 * Deletes a file or directory.
 * @param path - The path of the file or directory to delete.
 * @param missingOk - If true, do not throw an error if the file or directory does not exist. Defaults to false.
 */
export async function remove(path: string, missingOk = false): Promise<void> {
  await rm(path, { recursive: true, force: missingOk });
}

/**
 * Gets the last modified time of a file or directory.
 * @param path - The path of the file or directory.
 * @returns A promise that resolves to the last modified time as a Date object.
 */
export async function timeUpdated(path: string): Promise<Date> {
  return (await stat(path)).mtime;
}

/**
 * Gets the creation time of a file or directory.
 * @param path - The path of the file or directory.
 * @returns A promise that resolves to the creation time as a Date object.
 */
export async function timeCreated(path: string): Promise<Date> {
  return (await stat(path)).birthtime;
}

/**
 * Checks if a directory is empty.
 * @param path - The path of the directory to check.
 * @returns true if the directory is empty, false otherwise.
 * @throws {Error} Throws if the path is not a directory.
 */
export async function isEmpty(path: string): Promise<boolean> {
  const stats = await stat(path);
  if (stats.isFile()) {
    throw new Error("Path is not a directory.");
  }

  return (await readdir(path)).length === 0;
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
  await cp(src, dst, { recursive: true, force: true, errorOnExist: !existOk });
}

/**
 * Gets the size of a file or directory.
 * @param path - The path of the file or directory.
 * @returns A promise that resolves to the size of the file or directory in bytes.
 */
export async function size(path: string): Promise<number> {
  return (await stat(path)).size;
}

/**
 * Renames a file or directory.
 * @param src - The path of the file or directory to rename.
 * @param dst - The new path of the file or directory.
 */
export async function rename(src: string, dst: string): Promise<void> {
  await fsRename(src, dst);
}
