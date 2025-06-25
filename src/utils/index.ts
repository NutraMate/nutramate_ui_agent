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
