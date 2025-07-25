import PendingOverlay, {
  PendingOverlayProvider,
} from "@/components/pending-overlay";
import { ThemeProvider } from "@/components/theme-provider";
import { Toaster } from "@/components/ui/sonner";
import Updater from "@/components/updater";
import { ScannerProvider } from "@/hooks/use-scanner";
import { createRootRoute, Outlet } from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";

export const Route = createRootRoute({
  component: () => (
    <ThemeProvider defaultTheme="system" storageKey="vite-ui-theme">
      <PendingOverlayProvider>
        <ScannerProvider>
          <Updater />
          <PendingOverlay />
          <Outlet />
          <TanStackRouterDevtools />
        </ScannerProvider>
      </PendingOverlayProvider>
      <Toaster position="top-right" richColors closeButton />
    </ThemeProvider>
  ),
});
