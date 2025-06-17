import * as FileSystem from "@/api/file-system";
import { join, normalize } from "@tauri-apps/api/path";
import { basename } from "@/utils";
import { Work } from "./work";

export interface fetchWorkMetadataOptions {
  searchTerm?: string;
  sortBy?: "name" | "numDocuments" | "numCompletedDocuments" | "timeUpdated";
  sortOrder?: "asc" | "desc";
}

export interface WorkMetadata {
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
export async function fetchWorkMetadata(
  options?: fetchWorkMetadataOptions,
): Promise<WorkMetadata[]> {
  const { searchTerm, sortBy = "name", sortOrder = "asc" } = options || {};

  let workPaths = await FileSystem.listDir(await getStoragePath());

  if (searchTerm !== undefined && searchTerm !== "") {
    workPaths = workPaths.filter((workPath) =>
      basename(workPath).toLowerCase().includes(searchTerm.toLowerCase()),
    );
  }

  const workMetadataContainer: WorkMetadata[] = await Promise.all(
    workPaths.map(async (path) => {
      const name = basename(path);
      const work = new Work(name);

      return {
        name,
        numDocuments: Array.from(work.prescriptions).length,
        numCompletedDocuments: (
          await Promise.all(
            Array.from(work.prescriptions).map(async (prescription) =>
              prescription.isSentSuccessfully(),
            ),
          )
        ).filter(Boolean).length,
        timeUpdated: await work.timeUpdated(),
      };
    }),
  );

  switch (sortBy) {
    case "name": {
      workMetadataContainer.sort((a, b) => {
        const comparison = a.name.localeCompare(b.name);
        return sortOrder === "asc" ? comparison : -comparison;
      });
      break;
    }
    case "numDocuments": {
      workMetadataContainer.sort((a, b) => {
        const comparison = a.numDocuments - b.numDocuments;
        return sortOrder === "asc" ? comparison : -comparison;
      });
      break;
    }
    case "numCompletedDocuments": {
      workMetadataContainer.sort((a, b) => {
        const comparison = a.numCompletedDocuments - b.numCompletedDocuments;
        return sortOrder === "asc" ? comparison : -comparison;
      });
      break;
    }
    case "timeUpdated": {
      workMetadataContainer.sort((a, b) => {
        const comparison = b.timeUpdated.getTime() - a.timeUpdated.getTime();
        return sortOrder === "asc" ? comparison : -comparison;
      });
      break;
    }
  }

  return workMetadataContainer;
}

/**
 * Creates a new work in the storage.
 *
 * @param name - The name of the work to create.
 * @returns A promise that resolves to the created work.
 */
export async function createWork(name: string): Promise<WorkMetadata> {
  const work = new Work(name);
  await FileSystem.mkdir(await work.path(), true, true);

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
  const work = new Work(name);
  await FileSystem.copy(
    await work.path(),
    await normalize(await join(await getStoragePath(), "..", "archive", name)),
  );
}

export async function renameWork(name: string, newName: string): Promise<void> {
  const work = new Work(name);
  const newWork = new Work(newName);
  await FileSystem.rename(await work.path(), await newWork.path());
}

/**
 * Deletes a work from the storage.
 *
 * @param name - The name of the work to delete.
 * @returns A promise that resolves when the work has been successfully deleted.
 */

export async function deleteWork(name: string): Promise<void> {
  const work = new Work(name);
  await FileSystem.remove(await work.path());
}

let storagePath: string | null = null;

export async function getStoragePath(): Promise<string> {
  if (storagePath === null) {
    storagePath = await join(await FileSystem.rootDir(), "storage");
    await FileSystem.mkdir(storagePath, true, true);
  }
  return storagePath;
}
