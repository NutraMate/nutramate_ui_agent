import { createFileRoute } from "@tanstack/react-router";
import PrescriptionDropZone from "@/components/prescription-drop-zone";
import { ACCEPTED_PRESCRIPTION_IMAGE_FORMATS } from "@/utils/constants";
import { extractPrescription, savePrescription } from "@/api/storage";
import { toast } from "sonner";

export const Route = createFileRoute("/(authenticated)/workspace/$workName")({
  component: Page,
});

function Page() {
  const { workName } = Route.useParams();
  return (
    <div className="h-full w-full">
      <PrescriptionDropZone
        accept={ACCEPTED_PRESCRIPTION_IMAGE_FORMATS}
        onDrop={async (files) => {
          for (const file of files) {
            const json = await extractPrescription(file, workName);
            console.log(json);
            await savePrescription(
              json.doctor,
              json.patient,
              json.medicines,
              json.config,
            );
          }

          toast.success(
            `Successfully extracted ${files.length} prescription${
              files.length === 1 ? "" : "s"
            }.`,
          );
        }}
      />
    </div>
  );
}
