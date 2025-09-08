import InboundLoader from "@/components/inbound-loader";
import PrescriptionUploader from "@/components/prescription-uploader";
import { Button } from "@/components/ui/button";
import { ChevronDown, FolderUp, Printer } from "lucide-react";
import { toast } from "sonner";
import { useWorkspace } from "./-context";
import { useScanner } from "@/hooks/use-scanner";
import { useSettingsStore } from "@/stores/settings";

interface PrescriptionAdderProps {
  workName: string;
  onFiles: (files: File[]) => Promise<void>;
}

export default function PrescriptionAdder({
  workName,
  onFiles,
}: PrescriptionAdderProps) {
  const { state, dispatch, load, scan, save } = useWorkspace();
  const { isServiceInstalled } = useScanner();
  const selectedScannerIndex = useSettingsStore(
    (state) => state.selectedScannerIndex,
  );

  return (
    <div className="flex h-full w-full flex-col gap-2">
      <PrescriptionUploader
        onFiles={async (files) => {
          const toastId = toast.loading("Extracting prescriptions...");
          try {
            await onFiles(files);
          } catch (e) {
            toast.error(
              "Something went wrong while extracting prescriptions. Please try again.",
            );
            throw e;
          }
          toast.dismiss(toastId);
        }}
      />
      <div className="flex w-full gap-2">
        <Button
          variant="secondary"
          disabled={
            !isServiceInstalled ||
            selectedScannerIndex === null ||
            state.isScanningPrescriptions
          }
          onClick={async () => await scan()}
        >
          <Printer />
          Scan Prescriptions
        </Button>
        <InboundLoader
          workName={workName}
          onBeforeLoad={async () => {
            if (state.prescriptions.length === 0) {
              return;
            }

            const promise = Promise.all(
              state.prescriptions.map((prescription) => save(prescription)),
            );

            toast.promise(promise, {
              loading: "Saving Prescriptions...",
              error:
                "Something went wrong while saving prescriptions. Please try again later.",
            });
            await promise;
          }}
          onLoaded={async () => {
            dispatch({ type: "RESET" });
            toast.success(
              "Inbound prescriptions has been loaded successfully.",
            );
            await load();
          }}
        >
          <Button variant="secondary">
            <FolderUp />
            Load Inbound Prescriptions
            <ChevronDown />
          </Button>
        </InboundLoader>
      </div>
    </div>
  );
}
