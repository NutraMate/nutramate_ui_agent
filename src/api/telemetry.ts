import type { Prescription as ExtractorPrescription } from "@/api/extractor";
import type { Prescription as StoragePrescription } from "@/api/storage";
import { authFetch, raiseForStatus } from ".";
import { useAuthStore } from "@/store/auth-store";
import snakecaseKeys from "snakecase-keys";
import { UnauthorizedError } from "./errors";
import { VITE_TELEMETRY_HOST } from "@/utils/env";
import { info } from "@tauri-apps/plugin-log";

const TELEMETRY_URL = new URL("/api/prescription", VITE_TELEMETRY_HOST);

/**
 * Sends telemetry data to the API.
 *
 * @param workName - The name of the work under which the prescription is being edited.
 * @param extracted - The extracted prescription data.
 * @param modified - The modified prescription data.
 * @param agentReturnCode - The return code of the agent process.
 */
export async function send(
  workName: string,
  extracted: Omit<ExtractorPrescription, "PDF">,
  modified: StoragePrescription,
  agentReturnCode: number,
) {
  const user = useAuthStore.getState().user;
  if (!user) {
    throw new UnauthorizedError(
      "Cannot send telemetry while the user is not logged in.",
    );
  }

  info(
    `Sending telemetry for prescription '${modified.name}' in work '${workName}'...`,
  );

  const body = {
    pharmacyId: user.id,
    workName,
    prescriptionName: modified.name,
    patient: {
      firstName:
        extracted["Patient-Details"]["First-Name"] ===
        modified["Patient-Details"]["First-Name"],
      lastName:
        extracted["Patient-Details"]["Last-Name"] ===
        modified["Patient-Details"]["Last-Name"],
      phn: extracted["Patient-Details"].PHN === modified["Patient-Details"].PHN,
    },
    doctor: {
      firstName:
        extracted["Doctor-Details"]["First-Name"] ===
        modified["Doctor-Details"]["First-Name"],
      lastName:
        extracted["Doctor-Details"]["Last-Name"] ===
        modified["Doctor-Details"]["Last-Name"],
    },
    drugs: modified["Medicine-Details"].map((m, i) => ({
      drugName: m.GenericName === extracted["Medicine-Details"][i].GenericName,
      rxName: m.BrandName === extracted["Medicine-Details"][i].BrandName,
      strength: m.Strength === extracted["Medicine-Details"][i].Strength,
      form: m.Form === extracted["Medicine-Details"][i].Form,
      sig:
        m["Sig-Instruction"] ===
        extracted["Medicine-Details"][i]["Sig-Instruction"],
      dispQty: m.Quantity === extracted["Medicine-Details"][i].Quantity,
      refills: m.Refills === extracted["Medicine-Details"][i].Refills,
      daysSupply: m.Days === extracted["Medicine-Details"][i].Days,
      route: m.Route === extracted["Medicine-Details"][i].Route,
    })),
    drugsExtracted: extracted["Medicine-Details"],
    drugsModified: modified["Medicine-Details"],
    agentReturnCode,
  };

  const response = await authFetch(TELEMETRY_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(snakecaseKeys(body)),
  });

  raiseForStatus(response);
}
