import { detectWindowsVersion } from "@/api/commands";

export const WINDOWS_VERSION = await detectWindowsVersion();
