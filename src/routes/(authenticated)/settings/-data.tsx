import { FileUp, Info, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { info } from "@tauri-apps/plugin-log";
import { useAuthStore } from "@/stores/auth";
import { open } from "@tauri-apps/plugin-dialog";
import { count as countDoctors, upload as uploadDoctors } from "@/api/doctor";
import {
  type DrugCount,
  count as countDrugs,
  upload as uploadDrugs,
} from "@/api/drug";
import { Section } from ".";

export default function Data() {
  const user = useAuthStore((state) => state.user);
  const [isUploadingDoctor, setIsUploadingDoctor] = useState(false);
  const [isUploadingActiveDrugs, setIsUploadingActiveDrugs] = useState(false);
  const [isUploadingInactiveDrugs, setIsUploadingInactiveDrugs] =
    useState(false);
  const [doctorCount, setDoctorCount] = useState<number | null>(null);
  const [drugCounts, setDrugCounts] = useState<DrugCount | null>(null);

  useEffect(() => {
    if (!user) {
      return;
    }

    (async () => {
      const count = await countDoctors(user);
      setDoctorCount(count);
    })();
  }, [user]);

  useEffect(() => {
    if (!user) {
      return;
    }

    (async () => {
      const count = await countDrugs(user);
      setDrugCounts(count);
    })();
  }, [user]);

  async function onDrugUpload(isActive: boolean) {
    if (!user) {
      throw new Error(
        "Cannot upload drug data while the user is not logged in.",
      );
    }

    const path = await open({
      filters: [
        {
          name: "CSV",
          extensions: ["csv"],
        },
      ],
      directory: false,
    });

    if (!path) {
      return;
    }

    if (isActive) {
      setIsUploadingActiveDrugs(true);
    } else {
      setIsUploadingInactiveDrugs(true);
    }

    const toastId = toast.loading("Uploading drug data...");

    try {
      await uploadDrugs(user, path, isActive);
      const count = await countDrugs(user);
      setDrugCounts(count);
      toast.success("Drug data has been uploaded successfully.", {
        id: toastId,
      });
    } catch (e) {
      toast.error("Something went wrong while uploading drug data.", {
        id: toastId,
      });
      throw e;
    } finally {
      setIsUploadingActiveDrugs(false);
      setIsUploadingInactiveDrugs(false);
    }
  }

  return (
    <div className="flex flex-col gap-10">
      <Section
        title="Doctor"
        description="Upload CSV files to manage your doctors."
      >
        {doctorCount === null ? (
          <div className="flex items-center gap-2">
            <Loader2 className="animate-spin" />
            <p>Loading...</p>
          </div>
        ) : (
          <div className="rounded-lg border border-muted-background p-8">
            <p className="font-bold text-2xl">{doctorCount}</p>
            <p className="text-muted-foreground text-sm">Doctors</p>
          </div>
        )}
        <Button
          variant="secondary"
          disabled={isUploadingDoctor}
          onClick={async () => {
            if (!user) {
              throw new Error(
                "Cannot upload doctor data while the user is not logged in.",
              );
            }

            const path = await open({
              filters: [
                {
                  name: "CSV",
                  extensions: ["csv"],
                },
              ],
              directory: false,
            });

            if (!path) {
              return;
            }

            setIsUploadingDoctor(true);
            info("Uploading doctor data...");

            const promise = uploadDoctors(user, path);
            toast.promise(promise, {
              loading: "Uploading doctor data...",
              success: "Doctor data has been uploaded successfully.",
              error:
                "Something went wrong while uploading doctor data. Please try again later.",
            });

            try {
              await promise;
            } finally {
              setIsUploadingDoctor(false);
            }
          }}
        >
          {isUploadingDoctor ? (
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <FileUp />
          )}
          Upload Doctor Data
        </Button>
      </Section>
      <Section
        title="Drug"
        description="Upload CSV files to manage your drug inventory."
      >
        {drugCounts ? (
          <div className="flex flex-col gap-4">
            <div className="grid grid-cols-3 gap-6">
              <div className="rounded-lg border border-muted-background p-8">
                <p className="font-bold text-2xl">{drugCounts.total}</p>
                <p className="text-muted-foreground text-sm">Total Drugs</p>
              </div>
              <div className="rounded-lg border border-muted-background p-8">
                <p className="font-bold text-2xl">{drugCounts.inactive}</p>
                <p className="text-muted-foreground text-sm">Inactive Drugs</p>
              </div>
              <div className="rounded-lg border border-muted-background p-8">
                <p className="font-bold text-2xl">{drugCounts.active}</p>
                <p className="text-muted-foreground text-sm">Active Drugs</p>
              </div>
            </div>
            <div className="flex gap-4">
              <Button
                variant="secondary"
                disabled={isUploadingInactiveDrugs}
                onClick={async () => await onDrugUpload(false)}
              >
                {isUploadingInactiveDrugs ? (
                  <Loader2 className="animate-spin" />
                ) : (
                  <FileUp />
                )}
                Upload Inactive Drugs Data
              </Button>
              <Button
                variant="secondary"
                disabled={isUploadingActiveDrugs}
                onClick={async () => await onDrugUpload(true)}
              >
                {isUploadingActiveDrugs ? (
                  <Loader2 className="animate-spin" />
                ) : (
                  <FileUp />
                )}
                Upload Active Drugs Data
              </Button>
            </div>
            <p className="flex items-center gap-1 text-muted-foreground text-sm">
              <Info className="size-4" /> We recommend updating inactive drugs
              first, followed by active drugs.
            </p>
          </div>
        ) : (
          <div className="flex items-center gap-4">
            <Loader2 className="animate-spin" />
            <p>Loading...</p>
          </div>
        )}
      </Section>
    </div>
  );
}
