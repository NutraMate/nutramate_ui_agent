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
import { warn, error, info } from "@tauri-apps/plugin-log";
import { z } from "zod";
import { authFetch } from "@/api";
import { useAuthStore } from "@/stores/auth-store";
import {
  VITE_LICENSE_PROVIDER_HOST,
  VITE_WEB_TWAIN_LICENSE_KEY,
} from "@/utils/env";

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
  isServiceInstalled: boolean;
  viewer: RefObject<HTMLDivElement | null>;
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
  const containerId = useId();
  const [scanner, setScanner] = useState<WebTwain | null>(null);
  const [isServiceInstalled, setIsServiceInstalled] = useState(false);
  const container = useRef<HTMLDivElement>(null);

  let isCancelled = false;

  useEffect(() => {
    if (!isLoggedIn) {
      return;
    }

    async function onNotFound() {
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
        return;
      }

      try {
        await Dynamsoft.DWT.Load();
      } catch (e) {
        console.error(e);
        error(`Failed to load Dynamsoft Service: ${JSON.stringify(e)}`);
        return;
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
        setScanner(scanner);
        setIsServiceInstalled(true);
      };
    })();

    return () => {
      isCancelled = true;
      Dynamsoft.DWT.Unload();
    };
  }, [isLoggedIn, containerId, isCancelled]);

  return (
    <ScannerContext.Provider
      value={{ scanner, isServiceInstalled, viewer: container }}
    >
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
