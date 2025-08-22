import { invoke } from "@tauri-apps/api/core";

/**
 * Generates a unique path by appending a number to the file name if the file already exists.
 *
 * If the file already exists, the function will append a number starting from 1 to the file name
 * until it finds a name that does not exist. The number is appended right before the file extension
 * (if any).
 *
 * If the file does not exist, the function will return the original path.
 *
 * @throws {Error} If the path is invalid or if there's an error while checking the file existence.
 *
 * @param  path - The path of the file or directory.
 * @returns A promise that resolves to the unique path.
 */
export async function getUniquePath(path: string): Promise<string> {
  try {
    return await invoke<string>("get_unique_path", { path });
  } catch (e) {
    throw new Error(`Failed to get unique path: ${e}`);
  }
}

/**
 * Copies a directory from the source path to the destination path.
 *
 * This function invokes a Tauri command to perform the directory copy operation.
 *
 * @param src - The path of the source directory to copy.
 * @param dst - The path of the destination directory.
 * @returns A promise that resolves when the directory has been successfully copied.
 * @throws {Error} If the directory copy operation fails.
 */
export async function copyDirectory(src: string, dst: string): Promise<void> {
  try {
    await invoke("copy_directory", { src, dst });
  } catch (e) {
    throw new Error(`Failed to copy directory: ${e}`);
  }
}

/**
 * Decodes a base64 string to a Uint8Array.
 *
 * This function calls a Tauri command to decode a base64 string provided as input
 * and returns the decoded data as a Uint8Array.
 *
 * @param data - The base64 encoded string to decode.
 * @returns A promise that resolves to the decoded data as a Uint8Array.
 * @throws {Error} If the decoding process fails.
 */
export async function decodeBase64(data: string): Promise<Uint8Array> {
  try {
    return await invoke<Uint8Array>("decode_base64", { data });
  } catch (e) {
    throw new Error(`Failed to decode base64: ${e}`);
  }
}

interface Version {
  major: number;
  minor: number;
}

/**
 * Detects the Windows version.
 *
 * Note: If the major version is 10 and the build number is 22000 or greater, this function will return 11 as the major version.
 *
 * @returns A promise that resolves to the detected Windows version.
 * @throws {Error} If the version cannot be detected.
 */
export async function detectWindowsVersion(): Promise<Version> {
  try {
    return await invoke<Version>("detect_windows_version");
  } catch (e) {
    throw new Error(`Failed to detect windows version: ${e}`);
  }
}

/**
 * Returns the number of pages in the given PDF document.
 *
 * @param pdf - The PDF document in bytes.
 * @returns A promise that resolves to the number of pages in the PDF document.
 * @throws {Error} If the PDF document cannot be loaded or if there's an error while retrieving the page count.
 */
export async function pdfNumPages(pdf: Uint8Array): Promise<number> {
  try {
    return await invoke<number>("pdf_num_pages", { pdf });
  } catch (e) {
    throw new Error(`Failed to get PDF page count: ${e}`);
  }
}

/**
 * Generates thumbnails for the given PDF document,
 * with each thumbnail encoded as a JPEG image.
 *
 * @param pdf - The PDF document in bytes.
 * @returns A promise that resolves to the thumbnails as a vector of base64-encoded strings.
 * @throws {Error} If the PDF document cannot be loaded, or if any
 * page fails to render or encode as a JPEG image.
 */
export async function pdfThumbnails(pdf: Uint8Array): Promise<Uint8Array[]> {
  try {
    const thumbnails = await invoke<string[]>("pdf_thumbnails", { pdf });
    return await Promise.all(
      thumbnails.map((thumbnail) => decodeBase64(thumbnail)),
    );
  } catch (e) {
    throw new Error(`Failed to get PDF thumbnails: ${e}`);
  }
}

/**
 * Deletes the specified pages from the PDF document and returns the modified PDF document in bytes.
 *
 * @param pdf - The PDF document in bytes.
 * @param indexes - The indexes of the pages to delete.
 * @returns A promise that resolves to the modified PDF document in bytes.
 * @throws {Error} If the deletion process fails.
 */
export async function pdfDeletePages(
  pdf: Uint8Array,
  indexes: number[],
): Promise<Uint8Array> {
  try {
    return await invoke<Uint8Array>("pdf_delete_pages", { pdf, indexes });
  } catch (e) {
    throw new Error(`Failed to delete PDF pages: ${e}`);
  }
}
