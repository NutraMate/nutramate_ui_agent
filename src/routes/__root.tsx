import PendingOverlay, {
  PendingOverlayProvider,
} from "@/components/pending-overlay";
import { ThemeProvider } from "@/components/theme-provider";
import Updater from "@/components/updater";
import { createRootRoute, Outlet } from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";

export const Route = createRootRoute({
  component: () => (
    <ThemeProvider defaultTheme="system" storageKey="vite-ui-theme">
      <PendingOverlayProvider>
        <Updater />
        <PendingOverlay />
        <Outlet />
        <TanStackRouterDevtools />
      </PendingOverlayProvider>
    </ThemeProvider>
  ),
});
