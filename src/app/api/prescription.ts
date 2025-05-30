export async function extract(buffer: Buffer): Promise<unknown> {
  const response = fetch("");

  return (await response).json();
}
