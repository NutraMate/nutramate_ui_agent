import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useState,
} from "react";
import Dynamsoft from "dwt";
import type { WebTwain } from "dwt/dist/types/WebTwain";
import { warn, error, info } from "@tauri-apps/plugin-log";
import { z } from "zod";
import { authFetch } from "@/api";
import { useAuthStore } from "@/stores/auth";
import {
  VITE_LICENSE_PROVIDER_HOST,
  VITE_WEB_TWAIN_LICENSE_KEY,
} from "@/utils/env";
import { download } from "@tauri-apps/plugin-upload";
import { tempDir } from "@/api/file-system";
import { Command } from "@tauri-apps/plugin-shell";
import { useSettingsStore } from "@/stores/settings";

export const ScannerErrorSchema = z.object({
  code: z.number(),
  message: z.string(),
});

export type ScannerError = z.infer<typeof ScannerErrorSchema>;

export const SCANNER_SERVICE_FILE_NAME = "DynamicWebTWAINServiceSetup.msi";

export class UserCancelledError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "UserCancelledError";
  }
}

export const scannerDeviceType =
  Dynamsoft.DWT.EnumDWT_DeviceType.TWAINSCANNER |
  Dynamsoft.DWT.EnumDWT_DeviceType.WIASCANNER |
  Dynamsoft.DWT.EnumDWT_DeviceType.ESCLSCANNER;

const ScannerContext = createContext<{
  scanner: WebTwain | null;
  isServiceInstalled: boolean;

  initScanner: () => Promise<void>;
  installScannerService: (
    progressHandler?: (params: { progress: number; total: number }) => void,
  ) => Promise<void>;
  uninstallScannerService: () => Promise<void>;
} | null>(null);

async function getLicenseKey() {
  if (import.meta.env.DEV) {
    info("Using trial license key for web twain");
    console.info("Using trial license key for web twain");
    return VITE_WEB_TWAIN_LICENSE_KEY;
  }

  const response = await authFetch(
    new URL("/license/web-twain", new URL(VITE_LICENSE_PROVIDER_HOST)),
  );

  if (!response.ok) {
    throw new Error(
      `Server for the Web TWAIN license key didn't respond ok: ${response.status} ${response.statusText}}`,
    );
  }

  return await response.text();
}

export function ScannerProvider({ children }: { children: React.ReactNode }) {
  const isLoggedIn = useAuthStore((state) => state.isLoggedIn);
  const updateSettings = useSettingsStore((state) => state.update);
  const containerId = useId();
  const [scanner, setScanner] = useState<WebTwain | null>(null);
  const [isServiceInstalled, setIsServiceInstalled] = useState(false);

  const initScanner = useCallback(async () => {
    info("Initializing scanner...");

    async function onNotFound() {
      setIsServiceInstalled(false);
      updateSettings({ selectedScannerIndex: null });

      warn("Dynamsoft Service not installed");
      console.warn("Dynamsoft Service not installed");
    }

    Dynamsoft.OnWebTwainNotFoundOnWindowsCallback = onNotFound;
    Dynamsoft.OnWebTwainNotFoundOnMacCallback = onNotFound;
    Dynamsoft.OnWebTwainNotFoundOnLinuxCallback = onNotFound;

    Dynamsoft.DWT.ResourcesPath = "/dwt-resources";
    Dynamsoft.DWT.Containers = [
      {
        WebTwainId: "dwtObject",
        ContainerId: containerId,
      },
    ];

    // Hide loading spinner
    Dynamsoft.DWT.OnWebTwainPreExecute = () => {};
    Dynamsoft.DWT.OnWebTwainPostExecute = () => {};

    if (!isLoggedIn) {
      setScanner(null);
      return;
    }

    try {
      Dynamsoft.DWT.ProductKey = await getLicenseKey();
    } catch (e) {
      error(`Failed to fetch Web TWAIN license key: ${JSON.stringify(e)}`);
      throw e;
    }

    try {
      await Dynamsoft.DWT.Load();
    } catch (e) {
      error(`Failed to load Dynamsoft Service: ${JSON.stringify(e)}`);
      throw e;
    }

    Dynamsoft.DWT.OnWebTwainReady = () => {
      const scanner = Dynamsoft.DWT.GetWebTwain(containerId);
      if (!scanner) {
        console.error(
          "Failed to get Web TWAIN scanner due to an unknown error",
        );
        error("Failed to get Web TWAIN scanner due to an unknown error");
        Dynamsoft.DWT.Unload();
        return;
      }

      scanner.IfShowProgressBar = false;
      setIsServiceInstalled(true);
      setScanner(scanner);
    };
  }, [containerId, isLoggedIn, updateSettings]);

  const installScannerService = useCallback(
    async (
      progressHandler?: (params: { progress: number; total: number }) => void,
    ) => {
      const path = `${await tempDir()}${SCANNER_SERVICE_FILE_NAME}`;
      info(`Downloading Dynamsoft Service to ${path}`);

      await download(
        new URL(
          `/installer/${SCANNER_SERVICE_FILE_NAME}`,
          new URL(VITE_LICENSE_PROVIDER_HOST),
        ).toString(),
        path,
        ({ progressTotal, total }) => {
          progressHandler?.({
            progress: progressTotal,
            total,
          });
        },
      );

      const result = await Command.create("msiexec", [
        "/i",
        path,
        "/qb",
      ]).execute();

      switch (result.code) {
        case 0:
          return;
        case 1602:
          throw new UserCancelledError(
            "Dynamsoft Service installation cancelled by user",
          );
        default:
          throw new Error(
            `Dynamsoft Service installation failed with exit code ${result.code}`,
          );
      }
    },
    [],
  );

  const uninstallScannerService = useCallback(async () => {
    const psScript = `
    Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* ,
                     HKLM:\\Software\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* |
    Where-Object { $_.DisplayName -like "*Dynamic Web TWAIN*" } |
    ForEach-Object {
      & msiexec.exe /x "$($_.PSChildName)" /qb
    }
  `;
    const result = await Command.create("powershell", [
      "-NoProfile",
      "-ExecutionPolicy",
      "Bypass",
      "-Command",
      psScript,
    ]).execute();

    switch (result.code) {
      case 0:
        Dynamsoft.DWT.Unload();

        setIsServiceInstalled(false);
        setScanner(null);
        updateSettings({ selectedScannerIndex: null });
        return;
      case 1602:
        throw new UserCancelledError(
          "Dynamsoft Service uninstallation cancelled by user",
        );
      default:
        throw new Error(
          `Dynamsoft Service uninstallation failed with exit code ${result.code}`,
        );
    }
  }, [updateSettings]);

  useEffect(() => {
    if (!isLoggedIn) {
      return;
    }

    initScanner();
  }, [isLoggedIn, initScanner]);

  return (
    <ScannerContext.Provider
      value={{
        scanner,
        isServiceInstalled,
        initScanner,
        installScannerService,
        uninstallScannerService,
      }}
    >
      <div className="hidden" id={containerId} />
      {children}
    </ScannerContext.Provider>
  );
}

export function useScanner() {
  const context = useContext(ScannerContext);
  if (context === null) {
    throw new Error("useScanner must be used inside ScannerProvider");
  }
  return context;
}
