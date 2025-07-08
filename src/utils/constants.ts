import { detectWindowsVersion } from "@/api/commands";

export const ACCEPTED_PRESCRIPTION_IMAGE_FORMATS = [
  ".jpeg",
  ".png",
  ".tiff",
  ".pdf",
];

export const WINDOWS_VERSION = await detectWindowsVersion();
