import {
  createContext,
  type RefObject,
  useContext,
  useEffect,
  useId,
  useRef,
  useState,
} from "react";
import Dynamsoft from "dwt";
import type { WebTwain } from "dwt/dist/types/WebTwain";
import { error } from "@tauri-apps/plugin-log";
import { join, resourceDir } from "@tauri-apps/api/path";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { openPath } from "@tauri-apps/plugin-opener";
import { exit } from "@tauri-apps/plugin-process";
import { z } from "zod";
import { authFetch } from "@/api";
import { useAuthStore } from "@/stores/auth-store";
import { VITE_LICENSE_PROVIDER_HOST } from "@/utils/env";

export const ScannerErrorSchema = z.object({
  code: z.number(),
  message: z.string(),
});

export type ScannerError = z.infer<typeof ScannerErrorSchema>;

export const scannerDeviceType =
  Dynamsoft.DWT.EnumDWT_DeviceType.TWAINSCANNER |
  Dynamsoft.DWT.EnumDWT_DeviceType.WIASCANNER |
  Dynamsoft.DWT.EnumDWT_DeviceType.ESCLSCANNER;

const ScannerContext = createContext<{
  scanner: WebTwain | null;
  viewer: RefObject<HTMLDivElement | null>;
} | null>(null);

async function getLicenseKey() {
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
  const containerId = useId();
  const [scanner, setScanner] = useState<WebTwain | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const [isAlertOpen, setIsAlertOpen] = useState(false);

  let isCancelled = false;

  useEffect(() => {
    if (!isLoggedIn) {
      return;
    }

    async function onNotFound() {
      error("Dynamsoft Service not installed");
      console.error("Dynamsoft Service not installed");

      setIsAlertOpen(true);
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

    (async () => {
      if (isCancelled || !isLoggedIn) {
        setScanner(null);
        return;
      }

      try {
        Dynamsoft.DWT.ProductKey = await getLicenseKey();
      } catch (e) {
        console.error(e);
        error(`Failed to fetch Web TWAIN license key: ${JSON.stringify(e)}`);
      }

      try {
        await Dynamsoft.DWT.Load();
      } catch (e) {
        console.error(e);
        error(`Failed to load Dynamsoft Service: ${JSON.stringify(e)}`);
        return;
      }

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
      setScanner(scanner);
    })();

    return () => {
      isCancelled = true;
      Dynamsoft.DWT.Unload();
    };
  }, [isLoggedIn, containerId, isCancelled]);

  return (
    <ScannerContext.Provider value={{ scanner, viewer: container }}>
      <AlertDialog open={isAlertOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Dynamsoft Service Not Installed</AlertDialogTitle>
          </AlertDialogHeader>
          <AlertDialogDescription>
            Dynamsoft Service is required for scanner functionality. Please
            install it and restart the application.
          </AlertDialogDescription>
          <AlertDialogFooter>
            <AlertDialogAction asChild>
              <Button
                onClick={async () => {
                  setIsAlertOpen(false);

                  const resourceDirPath = await resourceDir();
                  const distPath = await join(resourceDirPath, "dist");
                  await openPath(distPath);

                  await exit(0);
                }}
              >
                OK
              </Button>
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      <div className="hidden" id={containerId} ref={container} />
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
