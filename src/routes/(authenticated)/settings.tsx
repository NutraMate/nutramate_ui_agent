import { createFileRoute } from "@tanstack/react-router";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Bot,
  Check,
  Database,
  Download,
  FileUp,
  History,
  Info,
  Loader2,
  Printer,
  Settings2,
} from "lucide-react";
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
import { toast } from "sonner";
import { info } from "@tauri-apps/plugin-log";
import { useAuthStore } from "@/stores/auth";
import { open } from "@tauri-apps/plugin-dialog";
import { count as countDoctors, upload as uploadDoctors } from "@/api/doctor";
import { check, type Update } from "@tauri-apps/plugin-updater";
import { getVersion } from "@tauri-apps/api/app";
import DownloadProgress from "@/components/download-progress";
import { Separator } from "@/components/ui/separator";
import { format } from "date-fns";
import Markdown from "react-markdown";
import {
  type DrugCount,
  count as countDrugs,
  upload as uploadDrugs,
} from "@/api/drug";

interface SettingsSearch {
  tabIndex?: number;
}

export const Route = createFileRoute("/(authenticated)/settings")({
  component: Page,
  validateSearch: (search: SettingsSearch) => {
    return {
      tabIndex: search.tabIndex || 0,
    };
  },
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

function SoftwareUpdate() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [isChecking, setIsChecking] = useState(false);
  const [isFailed, setIsFailed] = useState(false);
  const [update, setUpdate] = useState<Update | null>(null);
  const [currentVersion, setCurrentVersion] = useState<string | null>(null);

  const [downloadProgress, setDownloadProgress] = useState(0);
  const [downloadProgressTotal, setDownloadProgressTotal] = useState(0);

  useEffect(() => {
    setIsChecking(true);
    (async () => {
      try {
        const update = await check({
          headers: { Authorization: `Bearer ${accessToken}` },
        });
        setUpdate(update);

        if (update === null) {
          setCurrentVersion(await getVersion());
        }
      } catch (e) {
        setIsFailed(true);
        throw e;
      } finally {
        setIsChecking(false);
      }
    })();

    return () => {
      setIsChecking(false);
      setIsFailed(false);
      setUpdate(null);
    };
  }, [accessToken]);

  return (
    <Section
      title="Software Update"
      description="Keep NutraMate up to date with the latest features and security improvements."
    >
      <div className="flex items-center justify-center">
        {isFailed ? (
          "Something went wrong while checking for updates"
        ) : isChecking ? (
          <div className="flex flex-col items-center">
            <Loader2 className="animate-spin" />
            Checking for Updates...
          </div>
        ) : update ? (
          <div className="flex w-full flex-col gap-4">
            <div className="flex gap-24">
              <div>
                <p>Current Version</p>
                <p className="font-bold text-sm">v{update.currentVersion}</p>
              </div>
              <div>
                <p>New Version</p>
                <p className="font-bold text-sm">v{update.version}</p>
              </div>
            </div>
            <Separator />
            <div className="flex flex-col gap-1">
              <p className="font-semibold">What's New in v{update.version}</p>
              {update.date && (
                <p className="text-muted-foreground text-xs">
                  Released on{" "}
                  <time dateTime={update.date}>
                    {format(update.date, "MMMM d, yyyy")}
                  </time>
                </p>
              )}
            </div>
            <article className="prose dark:prose-invert max-w-full rounded-lg border-1 bg-muted p-2">
              <Markdown>{update.body}</Markdown>
            </article>
            {downloadProgress > 0 && downloadProgressTotal > 0 && (
              <DownloadProgress
                progress={downloadProgress}
                total={downloadProgressTotal}
              />
            )}
            <Separator />
            <Button
              className="w-full"
              disabled={downloadProgress > 0}
              onClick={async () => {
                try {
                  await update.downloadAndInstall((event) => {
                    switch (event.event) {
                      case "Started":
                        setDownloadProgressTotal(event.data.contentLength ?? 0);
                        return;
                      case "Progress":
                        setDownloadProgress(
                          (prev) => prev + event.data.chunkLength,
                        );
                        return;
                    }
                  });
                } catch (e) {
                  toast.error(
                    "Something went wrong while downloading the update. Please try again later.",
                  );
                  throw e;
                }
              }}
            >
              {downloadProgress > 0 ? (
                <Loader2 className="animate-spin" />
              ) : (
                <Download />
              )}
              Update and Restart
            </Button>
          </div>
        ) : (
          <div className="flex flex-col items-center">
            <Check className="size-12" />
            <p className="font-semibold">NutraMate is up to date</p>
            <p className="text-muted-foreground text-sm">v{currentVersion}</p>
          </div>
        )}
      </div>
    </Section>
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
        {downloadProgress && downloadProgressTotal && (
          <DownloadProgress
            progress={downloadProgress}
            total={downloadProgressTotal}
          />
        )}
        <Button
          disabled={downloadProgress > 0}
          variant="secondary"
          onClick={async () => {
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
              setDownloadProgress(0);
              setDownloadProgressTotal(0);
            }
          }}
        >
          {downloadProgress && <Loader2 className="animate-spin" />}Install
          Scanner Service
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

function Data() {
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
        {doctorCount ? (
          <div className="rounded-lg border border-muted-background p-8">
            <p className="font-bold text-2xl">{doctorCount}</p>
            <p className="text-muted-foreground text-sm">Doctors</p>
          </div>
        ) : (
          <div className="flex items-center gap-4">
            <Loader2 className="animate-spin" />
            <p>Loading...</p>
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

const tabsContents = [
  {
    title: "Software Update",
    Icon: History,
    Component: SoftwareUpdate,
  },
  {
    title: "Workspace",
    Icon: Settings2,
    Component: Workspace,
  },
  {
    title: "Scanner",
    Icon: Printer,
    Component: Scanner,
  },
  {
    title: "Agent",
    Icon: Bot,
    Component: Agent,
  },
  {
    title: "Data",
    Icon: Database,
    Component: Data,
  },
];

function Page() {
  const { tabIndex } = Route.useSearch();

  return (
    <Tabs defaultValue={tabsContents[tabIndex].title}>
      <h1 className="font-bold text-3xl">Settings</h1>
      <div className="flex h-full w-3/4 gap-6">
        {tabsContents.map(({ title, Component }) => (
          <TabsContent
            key={title}
            value={title}
            className="rounded-lg border p-4"
          >
            <Component />
          </TabsContent>
        ))}
        <TabsList className="flex h-full flex-col border p-4">
          {tabsContents.map(({ title, Icon }) => (
            <TabsTrigger
              key={title}
              value={title}
              className="w-full cursor-pointer justify-start"
            >
              <Icon />
              {title}
            </TabsTrigger>
          ))}
        </TabsList>
      </div>
    </Tabs>
  );
}
