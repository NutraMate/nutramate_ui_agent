import { createFileRoute } from "@tanstack/react-router";
import PrescriptionDropZone from "@/components/prescription-drop-zone";
import { ACCEPTED_PRESCRIPTION_IMAGE_FORMATS } from "@/utils/constants";

export const Route = createFileRoute("/(authenticated)/workspace/$workName")({
  component: Page,
});

function Page() {
  const { workName } = Route.useParams();
  return (
    <div className="h-full w-full">
      <h1>Work Name: {workName}</h1>

      <PrescriptionDropZone
        accept={ACCEPTED_PRESCRIPTION_IMAGE_FORMATS}
        onDrop={(files) => console.log(files)}
      />
    </div>
  );
}
