import { createFileRoute } from "@tanstack/react-router";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Bot, Loader2, Printer, Settings2 } from "lucide-react";
import adjudicationImage from "@/assets/adjudication.jpg";
import oldAdjudicationImage from "@/assets/adjudication-old.jpg";
import { useSettingsStore } from "@/stores/settings";
import { cn } from "@/lib/utils";
import { useEffect, useId, useState, type ReactNode } from "react";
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
import {
  scannerDeviceType,
  UserCancelledError,
  useScanner,
} from "@/hooks/use-scanner";
import type { Device } from "dwt/dist/types/WebTwain.Acquire";
import Dynamsoft from "dwt";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";
import { info } from "@tauri-apps/plugin-log";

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

function Scanner() {
  const { selectedScannerIndex, update } = useSettingsStore();
  const {
    scanner,
    isServiceInstalled,
    initScanner,
    installScannerService,
    uninstallScannerService,
  } = useScanner();
  const [devices, setDevices] = useState<Device[]>([]);

  const [isInstalling, setIsInstalling] = useState(false);
  const [downloadProgress, setDownloadProgress] = useState(0);
  const [downloadProgressTotal, setDownloadProgressTotal] = useState(0);
  const [isUninstalling, setIsUninstalling] = useState(false);

  useEffect(() => {
    if (!scanner) {
      return;
    }

    (async () => {
      setDevices(await scanner.GetDevicesAsync(scannerDeviceType, true));
    })();
  }, [scanner]);

  if (!isServiceInstalled) {
    return (
      <div className="flex flex-col gap-2">
        <p>To use the scanner feature, you must install the scanner service.</p>
        {isInstalling && (
          <Progress value={(downloadProgress / downloadProgressTotal) * 100} />
        )}
        <Button
          disabled={isInstalling}
          variant="secondary"
          onClick={async () => {
            setIsInstalling(true);
            try {
              await installScannerService(({ progress, total }) => {
                setDownloadProgress(progress);
                setDownloadProgressTotal(total);
              });

              info("Scanner service installed");

              // Wait enough time (hopefully) for the scanner service to be ready
              await new Promise((resolve) => setTimeout(resolve, 5000));

              await initScanner();
            } catch (e) {
              if (e instanceof UserCancelledError) {
                return;
              }
              toast.error(
                "Something went wrong while installing the scanner service. Please try again later.",
              );
              throw e;
            } finally {
              setIsInstalling(false);
              setDownloadProgress(0);
              setDownloadProgressTotal(0);
            }
          }}
        >
          {isInstalling && <Loader2 className="animate-spin" />}Install Scanner
          Service
        </Button>
      </div>
    );
  }

  if (!scanner) {
    return "Something went wrong";
  }

  function deviceTypeToString(
    deviceType: (typeof Dynamsoft.DWT.EnumDWT_DeviceType)[keyof typeof Dynamsoft.DWT.EnumDWT_DeviceType],
  ) {
    switch (deviceType) {
      case Dynamsoft.DWT.EnumDWT_DeviceType.TWAINSCANNER:
        return "TWAIN";
      case Dynamsoft.DWT.EnumDWT_DeviceType.WIASCANNER:
        return "WIA";
      case Dynamsoft.DWT.EnumDWT_DeviceType.ESCLSCANNER:
        return "eSCL";
      default:
        return "Unknown";
    }
  }

  return (
    <Section
      title="Scanner"
      description="Select a scanner to scan prescriptions."
    >
      {devices.length === 0 ? (
        <Loader2 className="animate-spin" />
      ) : (
        <RadioGroup
          defaultValue={selectedScannerIndex?.toString()}
          onValueChange={async (value) => {
            if (scanner === null) {
              throw new Error(
                "Cannot select scanner when scanner is not loaded.",
              );
            }
            const index = parseInt(value);
            update({ selectedScannerIndex: index });
            await scanner.SelectDeviceAsync(devices[index]);
          }}
        >
          {devices.map((device, i) => (
            <div key={device.displayName} className="flex items-center gap-2">
              <RadioGroupItem value={i.toString()} />
              {device.displayName} ({deviceTypeToString(device.deviceType)})
            </div>
          ))}
        </RadioGroup>
      )}
      <Button
        variant="secondary"
        disabled={isUninstalling}
        onClick={async () => {
          setIsUninstalling(true);
          try {
            await uninstallScannerService();

            info("Scanner service uninstalled");
          } catch (e) {
            if (e instanceof UserCancelledError) {
              return;
            }
            toast.error(
              "Something went wrong while uninstalling the scanner service. Please try again later.",
            );
            throw e;
          } finally {
            setIsUninstalling(false);
          }
        }}
      >
        {isUninstalling && <Loader2 className="animate-spin" />} Uninstall
        Scanner Service
      </Button>
    </Section>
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
  {
    value: "scanner",
    Icon: Printer,
    Component: Scanner,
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
