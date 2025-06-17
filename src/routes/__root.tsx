import Navbar from "@/components/navbar";
import Sidebar from "@/components/sidebar";
import { ThemeProvider } from "@/components/theme-provider";
import { SidebarProvider } from "@/components/ui/sidebar";
import { Toaster } from "@/components/ui/sonner";
import { createRootRoute, Outlet } from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";

export const Route = createRootRoute({
  component: () => (
    <SidebarProvider defaultOpen={false}>
      <ThemeProvider
        attribute="class"
        defaultTheme="system"
        enableSystem
        disableTransitionOnChange
      >
        <Sidebar />
        <div className="flex h-[calc(100vh-64px)] w-full flex-col bg-background px-5">
          <Navbar className="h-[64px]" />
          <Outlet />
        </div>
        <Toaster position="top-right" richColors closeButton />
      </ThemeProvider>

      <TanStackRouterDevtools />
    </SidebarProvider>
  ),
});
