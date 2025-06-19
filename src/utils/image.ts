import jsPDF from "jspdf";

/**
 * Converts an image buffer to a PDF buffer.
 *
 * @param image - The input image as a Buffer.
 * @returns A promise that resolves to the PDF content as a Buffer.
 */

export async function img2pdf(image: Uint8Array): Promise<Uint8Array> {
  const doc = new jsPDF();
  doc.addImage(image, 0, 0, 1920, 1080);
  return new Uint8Array(doc.output("arraybuffer"));
}
