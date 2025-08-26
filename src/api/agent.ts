import { AgentError } from "./errors";
import { getStoragePath, type Prescription } from "./storage";
import { Command } from "@tauri-apps/plugin-shell";
import { join } from "@tauri-apps/api/path";
import { info } from "@tauri-apps/plugin-log";
import { useAuthStore } from "@/stores/auth";

const INTERRUPTED_ERROR_CODE = -1;

interface DownloadWorkOptions {
  workName?: string;
  inboundCount?: number;
  deleteInbound?: boolean;
}

/**
 * Downloads the inbound prescriptions from the PMS
 *
 * @param options - The options for the download
 * @throws If the agent process fails to download the work.
 *
 * @returns The name of the work that agent worked on
 */
export async function downloadWork(options?: DownloadWorkOptions) {
  const { user } = useAuthStore.getState();

  if (!user) {
    throw new Error("Cannot download work when not logged in.");
  }

  const {
    workName = null,
    inboundCount = null,
    deleteInbound = false,
  } = options ?? {};

  const storagePath = await getStoragePath();

  const args = [
    "collect",
    "--inbound",
    await join(storagePath, "..", "inbound_storage"),
    "--work",
    storagePath,
    "--pharmacy_id",
    user.accountId,
  ];

  if (workName !== null) {
    args.push("--work-id", workName);
  }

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

  if (workName === null) {
    return lastLine;
  }

  return workName;
}

/**
 * Uploads a prescription to the PMS
 *
 * @param prescription - The prescription to upload
 *
 * @throws {AgentError} If the agent process fails to upload the prescription.
 */
export async function upload(prescription: Prescription) {
  const { user } = useAuthStore.getState();

  if (!user) {
    throw new Error("Cannot upload prescription when not logged in.");
  }

  const args = [
    "upload",
    "--folder",
    prescription.path,
    "--pharmacy_id",
    user.accountId,
  ];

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
