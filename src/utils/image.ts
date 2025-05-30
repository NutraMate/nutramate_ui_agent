import jsPDF from "jspdf";

/**
 * Converts an image buffer to a PDF buffer.
 *
 * @param image - The input image as a Buffer.
 * @returns A promise that resolves to the PDF content as a Buffer.
 */

export async function img2pdf(image: Buffer): Promise<Buffer> {
  const doc = new jsPDF();
  doc.addImage(image, 0, 0, 1920, 1080);
  return Buffer.from(doc.output("arraybuffer"));
}
