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

export const VITE_CRYPTO_HOST: string = import.meta.env.VITE_CRYPTO_HOST;

if (VITE_CRYPTO_HOST === undefined) {
  error("Missing VITE_CRYPTO_HOST environment variable.");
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

export const VITE_DOCTOR_HOST: string = import.meta.env.VITE_DOCTOR_HOST;

if (VITE_DOCTOR_HOST === undefined) {
  error("Missing VITE_DOCTOR_HOST environment variable.");
  exit(1);
}

export const VITE_DRUG_HOST: string = import.meta.env.VITE_DRUG_HOST;

if (VITE_DRUG_HOST === undefined) {
  error("Missing VITE_DRUG_HOST environment variable.");
  exit(1);
}

export const VITE_FEEDBACK_EMAIL_ADDRESS: string = import.meta.env
  .VITE_FEEDBACK_EMAIL_ADDRESS;

if (VITE_FEEDBACK_EMAIL_ADDRESS === undefined) {
  error("Missing VITE_FEEDBACK_EMAIL_ADDRESS environment variable.");
  exit(1);
}

export const VITE_WEB_TWAIN_LICENSE_KEY: string = import.meta.env
  .VITE_WEB_TWAIN_LICENSE_KEY;

if (VITE_WEB_TWAIN_LICENSE_KEY === undefined) {
  error("Missing VITE_WEB_TWAIN_LICENSE_KEY environment variable.");
  exit(1);
}

export const VITE_SENTRY_DSN: string = import.meta.env.VITE_SENTRY_DSN;

if (VITE_SENTRY_DSN === undefined) {
  error("Missing VITE_SENTRY_DSN environment variable.");
  exit(1);
}
