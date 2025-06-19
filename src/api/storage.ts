import * as FileSystem from "@/api/file-system";
import { join, normalize } from "@tauri-apps/api/path";
import { invoke } from "@tauri-apps/api/core";

export interface loadWorksOptions {
  searchTerm?: string;
  sortBy?: "name" | "numDocuments" | "numCompletedDocuments" | "timeUpdated";
  sortOrder?: "asc" | "desc";
}

export interface Work {
  name: string;
  numDocuments: number;
  numCompletedDocuments: number;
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
    numDocuments: 0,
    numCompletedDocuments: 0,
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
  await FileSystem.rename(await getWorkPath(name), await getWorkPath(newName));
}

/**
 * Deletes a work from the storage.
 *
 * @param name - The name of the work to delete.
 * @returns A promise that resolves when the work has been successfully deleted.
 */

export async function deleteWork(name: string): Promise<void> {
  await FileSystem.remove(await getWorkPath(name));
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
