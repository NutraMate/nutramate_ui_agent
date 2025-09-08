import { useSettingsStore } from "@/stores/settings";
import { useId } from "react";
import { Section, SectionOption } from ".";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  AdjudicationDecisionSchema,
  MedicineStatusSchema,
} from "@/api/storage";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";

export default function Workspace() {
  const { oldAdjudication, defaultValues, updateDefaultValues } =
    useSettingsStore();
  const fillLaterId = useId();
  const fillNowId = useId();

  return (
    <div className="flex flex-col gap-10">
      <Section
        title="Rx"
        description="Customize the Rx section to your preferences."
      >
        <SectionOption>
          <div>
            <p className="text-sm">Default Rx Status</p>
            <p className="text-muted-foreground text-xs">
              Changing this value will not affect existing prescriptions.
            </p>
          </div>
          <Select
            value={defaultValues.medicineStatus}
            onValueChange={(value) =>
              updateDefaultValues({
                medicineStatus: MedicineStatusSchema.parse(value),
              })
            }
          >
            <SelectTrigger>
              <SelectValue placeholder="Rx Status" />
            </SelectTrigger>
            <SelectContent>
              {MedicineStatusSchema.options.map((option) => (
                <SelectItem key={option} value={option}>
                  {option}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </SectionOption>
      </Section>
      <Section
        title="Submission"
        description="Customize how your prescriptions are submitted by the agent."
      >
        {oldAdjudication && (
          <SectionOption>
            <p className="text-sm">Default Adjudication</p>
            <RadioGroup
              className="flex gap-8"
              value={defaultValues.adjudicationDecision}
              onValueChange={(value) =>
                updateDefaultValues({
                  adjudicationDecision: AdjudicationDecisionSchema.parse(value),
                })
              }
            >
              <div className="flex items-center gap-2">
                <RadioGroupItem value="Fill Later" id={fillLaterId} />
                <Label className="text-nowrap" htmlFor={fillLaterId}>
                  Fill Later
                </Label>
              </div>
              <div className="flex items-center gap-2">
                <RadioGroupItem value="Fill Now" id={fillNowId} />
                <Label className="text-nowrap" htmlFor={fillNowId}>
                  Fill Now
                </Label>
              </div>
            </RadioGroup>
          </SectionOption>
        )}
        <SectionOption>
          <p className="text-sm">Default Continue On Failure</p>
          <Checkbox
            checked={defaultValues.continueOnFailure}
            onCheckedChange={(value) =>
              updateDefaultValues({ continueOnFailure: !!value })
            }
          />
        </SectionOption>
      </Section>
    </div>
  );
}
