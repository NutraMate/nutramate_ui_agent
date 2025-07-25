import { UnauthorizedError } from "@/api/errors";
import Navbar from "@/components/navbar";
import Sidebar from "@/components/sidebar";
import { SidebarProvider } from "@/components/ui/sidebar";
import { useAuthStore } from "@/store/authStore";
import { Outlet, createFileRoute, useNavigate } from "@tanstack/react-router";
import { error, info } from "@tauri-apps/plugin-log";
import { useEffect } from "react";

export const Route = createFileRoute("/(authenticated)")({
  component: Layout,
});

function Layout() {
  const user = useAuthStore((state) => state.user);
  const load = useAuthStore((state) => state.load);
  const navigate = useNavigate();

  useEffect(() => {
    (async () => {
      console.log(user);
      if (user) {
        return;
      }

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
  }, [user, navigate, load]);

  return (
    <SidebarProvider defaultOpen={false}>
      <Sidebar />
      <div className="flex h-screen w-full flex-col overflow-y-auto bg-background p-5 pt-0">
        <Navbar className="z-10 h-[64px]" />
        <div className="h-[calc(100%-64px)]">
          <Outlet />
        </div>
      </div>
    </SidebarProvider>
  );
}
