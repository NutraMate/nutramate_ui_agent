import adjudicationImage from "@/assets/adjudication.jpg";
import oldAdjudicationImage from "@/assets/adjudication-old.jpg";
import { useSettingsStore } from "@/stores/settings";
import { cn } from "@/lib/utils";
import { Checkbox } from "@/components/ui/checkbox";
import { Section, SectionOption } from ".";

export default function Agent() {
  const {
    oldAdjudication,
    defaultValues,
    updateOldAdjudication,
    updateDefaultValues,
  } = useSettingsStore();

  return (
    <div className="flex flex-col gap-10">
      <Section
        title="Adjudication"
        description="Select the available adjudication decisions for the agent."
      >
        <div className="flex gap-4">
          <button
            type="button"
            className={cn(
              "cursor-pointer rounded-md p-1 ring-2 ring-secondary",
              !oldAdjudication && "ring-primary",
            )}
            onClick={() => {
              if (!oldAdjudication) {
                return;
              }
              updateOldAdjudication(false);
            }}
          >
            <img
              src={adjudicationImage}
              alt="Adjudication"
              className="h-10 w-auto rounded-md"
            />
          </button>
          <button
            type="button"
            className={cn(
              "cursor-pointer rounded-md p-1 ring-2 ring-secondary",
              oldAdjudication && "ring-primary",
            )}
            onClick={() => {
              if (oldAdjudication) {
                return;
              }
              updateOldAdjudication(true);
            }}
          >
            <img
              src={oldAdjudicationImage}
              alt="Old Adjudication"
              className="h-10 w-auto rounded-md"
            />
          </button>
        </div>
      </Section>
      <Section
        title="Inbound Documents"
        description="Customize how the agent handles inbound documents."
      >
        <SectionOption>
          <p className="text-sm">Default Delete Inbound</p>
          <Checkbox
            checked={defaultValues.deleteInbound}
            onCheckedChange={(value) =>
              updateDefaultValues({ deleteInbound: !!value })
            }
          />
        </SectionOption>
      </Section>
    </div>
  );
}
