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
export function basename(path: string): string {
  const normalized = path.replace(/\\/g, "/");
  const parts = normalized.split("/");
  return parts[parts.length - 1];
}

/**
 * Asynchronously sorts an array based on a key extracted from each element.
 *
 * @template T - The type of elements in the array.
 * @param array - The array of elements to be sorted.
 * @param getKey - A function that returns a promise resolving to a number,
 * which is used as the key for sorting each element.
 * @returns A promise that resolves to a new array with the elements
 * sorted based on the extracted keys.
 */
export async function sort<T>(
  array: T[],
  getKey: (item: T) => Promise<number>,
) {
  const keys = await Promise.all(array.map(getKey));
  return array
    .map((item, index) => ({ item, key: keys[index] }))
    .sort((a, b) => a.key - b.key)
    .map((entry) => entry.item);
}

/**
 * Checks if the provided object is a record with string keys and unknown values.
 *
 * @param obj - The object to be checked.
 * @returns A boolean indicating whether the object is a record.
 */

export function isRecord(obj: unknown): obj is Record<string, unknown> {
  return typeof obj === "object" && obj !== null && !Array.isArray(obj);
}
