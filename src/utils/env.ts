import { error } from "@tauri-apps/plugin-log";
import { exit } from "@tauri-apps/plugin-process";

export const VITE_EXTRACTOR_HOST: string = import.meta.env.VITE_EXTRACTOR_HOST;

if (VITE_EXTRACTOR_HOST === undefined) {
  error("Missing VITE_EXTRACTOR_HOST environment variable.");
  exit(1);
}

export const VITE_LICENSE_PROVIDER_HOST: string = import.meta.env
  .VITE_LICENSE_PROVIDER_HOST;

if (VITE_LICENSE_PROVIDER_HOST === undefined) {
  error("Missing VITE_LICENSE_PROVIDER_HOST environment variable.");
  exit(1);
}

export const VITE_ENCRYPTOR_HOST: string = import.meta.env.VITE_ENCRYPTOR_HOST;

if (VITE_ENCRYPTOR_HOST === undefined) {
  error("Missing VITE_ENCRYPTOR_HOST environment variable.");
  exit(1);
}

export const VITE_AUTH_HOST: string = import.meta.env.VITE_AUTH_HOST;

if (VITE_AUTH_HOST === undefined) {
  error("Missing VITE_AUTH_HOST environment variable.");
  exit(1);
}

export const VITE_TELEMETRY_HOST: string = import.meta.env.VITE_TELEMETRY_HOST;

if (VITE_TELEMETRY_HOST === undefined) {
  error("Missing VITE_TELEMETRY_HOST environment variable.");
  exit(1);
}

export const VITE_EMAIL_HOST: string = import.meta.env.VITE_EMAIL_HOST;

if (VITE_EMAIL_HOST === undefined) {
  error("Missing VITE_EMAIL_HOST environment variable.");
  exit(1);
}
