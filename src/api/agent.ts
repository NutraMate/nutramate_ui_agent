import { AgentError } from "./errors";
import { getStoragePath, type Prescription } from "./storage";
import { Command } from "@tauri-apps/plugin-shell";
import { join } from "@tauri-apps/api/path";
import { info } from "@tauri-apps/plugin-log";

const INTERRUPTED_ERROR_CODE = -1;

interface DownloadWorkOptions {
  inboundCount?: number;
  deleteInbound?: boolean;
}

/**
 * Downloads the inbound prescriptions from the PMS
 *
 * @param options - The options for the download
 * @throws If the agent process fails to download the work.
 *
 * @returns The name of the newly created work by the agent
 */
export async function downloadWork(options?: DownloadWorkOptions) {
  const { inboundCount = null, deleteInbound = false } = options ?? {};

  const storagePath = await getStoragePath();

  const args = [
    "collect",
    "--inbound",
    await join(storagePath, "..", "inbound_storage"),
    "--work",
    storagePath,
  ];

  if (inboundCount !== null) {
    args.push("--inbound-count", inboundCount.toString());
  }

  if (deleteInbound) {
    args.push("--delete-inbound");
  }

  info(`Downloading work with arguments: ${args}`);

  const output = await Command.sidecar("bin/agent", args).execute();

  const lastLine = output.stdout.trimEnd().split(/\r?\n/).pop()?.trim();
  if (!lastLine) {
    throw new Error("The agent process didn't output anything.");
  }

  if (output.code !== 0) {
    throw new AgentError(
      lastLine.split(":").pop() ?? lastLine,
      output.code || INTERRUPTED_ERROR_CODE,
    );
  }

  return lastLine;
}

/**
 * Uploads a prescription to the PMS
 *
 * @param prescription - The prescription to upload
 *
 * @throws {AgentError} If the agent process fails to upload the prescription.
 */
export async function upload(prescription: Prescription) {
  const args = ["upload", "--folder", prescription.path];
  if (!prescription.startOver) {
    args.push("--no-start-over");
  }

  info(`Uploading prescription with arguments: ${args}`);

  const output = await Command.sidecar("bin/agent", args).execute();
  if (output.code !== 0) {
    const errorMessage =
      output.stdout.trimEnd().split(/\r?\n/).pop()?.split(":").pop() ??
      "Unknown error";
    throw new AgentError(errorMessage, output.code || INTERRUPTED_ERROR_CODE);
  }
}
