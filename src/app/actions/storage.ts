"use server";

import { listDir, mkdir, rootDir } from "@/app/actions/rpc/file-system";
import { join } from "node:path";
import { basename } from "@/utils";
import { Work } from "@/lib/api/work";

export interface loadWorkPathsOptions {
  searchTerm?: string;
  sortBy?: "name" | "numDocuments" | "numCompletedDocuments" | "timeUpdated";
  sortOrder?: "asc" | "desc";
}

/**
 * Loads the names of all works in the storage directory.
 *
 * The returned work names can be filtered by a search term and sorted by
 * name, number of documents, number of completed documents, or time updated.
 *
 * @param options - The options to load the work names with.
 * @param searchTerm The search term to filter work names by.
 * @param sortBy The field to sort work names by. Defaults to "name".
 * @param sortOrder The order to sort work names in. Defaults to "asc".
 * @returns A promise that resolves to the list of work names.
 */
export async function loadWorkNames(
  options?: loadWorkPathsOptions,
): Promise<string[]> {
  const { searchTerm, sortBy = "name", sortOrder = "asc" } = options || {};

  let workPaths = await listDir(await getStoragePath());

  if (searchTerm !== undefined && searchTerm !== "") {
    workPaths = workPaths.filter((workPath) =>
      basename(workPath).toLowerCase().includes(searchTerm.toLowerCase()),
    );
  }

  switch (sortBy) {
    case "name": {
      workPaths.sort((a, b) => {
        const aName = basename(a);
        const bName = basename(b);
        const comparison = aName.localeCompare(bName);
        return sortOrder === "asc" ? comparison : -comparison;
      });
      break;
    }
    case "numDocuments": {
      const workPathsWithCounts = await Promise.all(
        workPaths.map(async (path) => ({
          path,
          count: (await listDir(path)).length,
        })),
      );

      workPathsWithCounts.sort((a, b) => {
        const comparison = a.count - b.count;
        return sortOrder === "asc" ? comparison : -comparison;
      });

      workPaths = workPathsWithCounts.map((item) => item.path);
      break;
    }
    case "numCompletedDocuments": {
      const workPathsWithCounts = await Promise.all(
        workPaths.map(async (path) => {
          const work = await Work.loadWithPartialPrescriptions(basename(path));
          const successful = await Promise.all(
            Array.from(work.prescriptions).map((prescription) =>
              prescription.isSentSuccessfully(),
            ),
          );
          return { path, count: successful.filter(Boolean).length };
        }),
      );

      workPathsWithCounts.sort((a, b) => {
        const comparison = a.count - b.count;
        return sortOrder === "asc" ? comparison : -comparison;
      });

      workPaths = workPathsWithCounts.map(({ path }) => path);
      break;
    }
    case "timeUpdated": {
      const workPathsWithTimes = await Promise.all(
        workPaths.map(async (path) => {
          const work = await Work.loadWithPartialPrescriptions(basename(path));
          return { path, timeUpdated: await work.updatedAt() };
        }),
      );

      workPathsWithTimes.sort((a, b) => {
        const comparison = a.timeUpdated.getTime() - b.timeUpdated.getTime();
        return sortOrder === "asc" ? comparison : -comparison;
      });

      workPaths = workPathsWithTimes.map(({ path }) => path);
      break;
    }
  }

  return workPaths.map((path) => basename(path));
}

let storagePath: string | null = null;

export async function getStoragePath(): Promise<string> {
  if (storagePath === null) {
    storagePath = join(await rootDir(), "storage");
    await mkdir(storagePath, true, true);
  }
  return storagePath;
}
