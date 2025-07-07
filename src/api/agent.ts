import { AgentError } from "./errors";
import { getStoragePath, type Prescription } from "./storage";
import { Command } from "@tauri-apps/plugin-shell";
import { tempDir } from "@tauri-apps/api/path";

/**
 * Downloads the inbound prescriptions from the PMS
 *
 * @throws If the agent process fails to download the work.
 *
 * @returns The name of the newly created work by the agent
 */
export async function downloadWork() {
  const output = await Command.sidecar("bin/agent", [
    "collect",
    "--inbound",
    await tempDir(),
    "--work",
    await getStoragePath(),
  ]).execute();

  const lastLine = output.stdout.trimEnd().split(/\r?\n/).pop()?.trim();
  if (!lastLine) {
    throw new Error("The agent process didn't output anything.");
  }

  if (output.code !== 0) {
    throw new AgentError(lastLine);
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
  console.log(prescription.path);
  const args = ["upload", "--folder", prescription.path];
  if (!prescription.startOver) {
    args.push("--no-start-over");
  }

  const output = await Command.sidecar("bin/agent", args).execute();
  if (output.code !== 0) {
    console.log(output);
    const errorMessage =
      output.stdout.trimEnd().split(/\r?\n/).pop()?.split(":").pop() ??
      "Unknown error";
    throw new AgentError(errorMessage);
  }
}
