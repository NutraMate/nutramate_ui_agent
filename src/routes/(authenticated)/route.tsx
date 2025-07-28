import { UnauthorizedError } from "@/api/errors";
import Navbar from "@/components/navbar";
import PendingOverlay, {
  PendingOverlayProvider,
} from "@/components/pending-overlay";
import Sidebar from "@/components/sidebar";
import { SidebarProvider } from "@/components/ui/sidebar";
import Updater from "@/components/updater";
import { ScannerProvider } from "@/hooks/use-scanner";
import { useAuthStore } from "@/store/authStore";
import { Outlet, createFileRoute, useNavigate } from "@tanstack/react-router";
import { error, info } from "@tauri-apps/plugin-log";
import { useEffect } from "react";
import { redirect } from "@tanstack/react-router";

export const Route = createFileRoute("/(authenticated)")({
  component: Layout,
  beforeLoad: async () => {
    const { isRefreshTokenExpired } = useAuthStore.getState();
    if (isRefreshTokenExpired()) {
      console.info("Refresh token expired. Redirecting to the sign in page...");
      throw redirect({ to: "/sign-in" });
    }
  },
});

function Layout() {
  const isLoggedIn = useAuthStore((state) => state.isLoggedIn);
  const load = useAuthStore((state) => state.load);
  const navigate = useNavigate();

  useEffect(() => {
    if (isLoggedIn) {
      return;
    }

    (async () => {
      try {
        await load();
      } catch (e) {
        if (e instanceof UnauthorizedError) {
          const message =
            "User not logged in. Redirecting to the sign in page...";
          info(message);
          console.info(message);
          await navigate({
            to: "/sign-in",
          });
          return;
        }

        error(`Something went wrong while loading the auth store: ${e}`);
        console.error(e);
        throw e;
      }
    })();
  }, [isLoggedIn, navigate, load]);

  return (
    <PendingOverlayProvider>
      <Updater />
      <PendingOverlay />
      <ScannerProvider>
        <SidebarProvider defaultOpen={false}>
          <Sidebar />
          <div className="flex h-screen w-full flex-col overflow-y-auto bg-background p-5 pt-0">
            <Navbar className="z-10 h-[64px]" />
            <div className="h-[calc(100%-64px)]">
              <Outlet />
            </div>
          </div>
        </SidebarProvider>
      </ScannerProvider>
    </PendingOverlayProvider>
  );
}
