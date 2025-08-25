import { createFileRoute } from "@tanstack/react-router";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Bot, Settings2 } from "lucide-react";
import adjudicationImage from "@/assets/adjudication.jpg";
import oldAdjudicationImage from "@/assets/adjudication-old.jpg";
import { useSettingsStore } from "@/stores/settings-store";
import { cn } from "@/lib/utils";
import { useId, type ReactNode } from "react";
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

export const Route = createFileRoute("/(authenticated)/settings")({
  component: Page,
});

interface SectionProps {
  title: string;
  description: string;
  children: ReactNode;
}

function Section({ title, description, children }: SectionProps) {
  return (
    <section className="flex flex-col">
      <h3 className="text-nowrap font-medium text-xl">{title}</h3>
      <p className="mb-4 text-muted-foreground">{description}</p>
      <div className="flex flex-col gap-2">{children}</div>
    </section>
  );
}

function SectionOption({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-center justify-between rounded-lg border p-2">
      {children}
    </div>
  );
}

function Workspace() {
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

function Agent() {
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

const tabsContents = [
  {
    value: "workspace",
    Icon: Settings2,
    Component: Workspace,
  },
  {
    value: "agent",
    Icon: Bot,
    Component: Agent,
  },
];

/**
 * Converts a string to title case.
 *
 * @example
 * toTitle("hello") // "Hello"
 * toTitle("hello world") // "Hello world"
 *
 * @param value - The string to convert.
 * @returns The title cased string.
 */
function toTitle(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function Page() {
  return (
    <Tabs defaultValue={tabsContents[0].value}>
      <h1 className="font-bold text-3xl">Settings</h1>
      <div className="flex h-full w-3/4 gap-6">
        {tabsContents.map(({ value, Component }) => (
          <TabsContent
            key={value}
            value={value}
            className="rounded-lg border p-4"
          >
            <Component />
          </TabsContent>
        ))}
        <TabsList className="flex h-full flex-col border p-4">
          {tabsContents.map(({ value, Icon }) => (
            <TabsTrigger
              key={value}
              value={value}
              className="w-full cursor-pointer justify-start"
            >
              <Icon />
              {toTitle(value)}
            </TabsTrigger>
          ))}
        </TabsList>
      </div>
    </Tabs>
  );
}
