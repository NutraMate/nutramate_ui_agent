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
        <div className="flex h-[calc(100vh-64px)] w-full flex-col bg-background px-5">
          <Navbar className="h-[64px]" />
          <Outlet />
        </div>
        <Toaster position="top-right" richColors closeButton />
      </ThemeProvider>
    </SidebarProvider>
  );
}
