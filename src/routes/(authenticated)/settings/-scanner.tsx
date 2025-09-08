import { Loader2, Download } from "lucide-react";
import { useSettingsStore } from "@/stores/settings";
import { useEffect, useState } from "react";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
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
import DownloadProgress from "@/components/download-progress";
import { Section } from ".";

export default function Scanner() {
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
        {downloadProgress > 0 && downloadProgressTotal > 0 && (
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
          {downloadProgress > 0 ? (
            <Loader2 className="animate-spin" />
          ) : (
            <Download />
          )}
          Install Scanner Service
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
