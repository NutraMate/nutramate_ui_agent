import Navbar from "@/components/navbar";
import Sidebar from "@/components/sidebar";
import { ThemeProvider } from "@/components/theme-provider";
import { SidebarProvider } from "@/components/ui/sidebar";
import { Toaster } from "@/components/ui/sonner";
import { Outlet, createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/(authenticated)")({
  component: Layout,
});

function Layout() {
  return (
    <SidebarProvider defaultOpen={false}>
      <ThemeProvider
        attribute="class"
        defaultTheme="system"
        enableSystem
        disableTransitionOnChange
      >
        <Sidebar />
        <div className="flex h-screen w-full flex-col overflow-y-auto bg-background p-5 pt-0">
          <Navbar className="z-10 h-[64px]" />
          <div className="h-[calc(100%-64px)]">
            <Outlet />
          </div>
        </div>
        <Toaster position="top-right" richColors closeButton />
      </ThemeProvider>
    </SidebarProvider>
  );
}
