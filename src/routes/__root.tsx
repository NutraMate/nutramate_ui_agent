import { ThemeProvider } from "@/components/theme-provider";
import { Toaster } from "@/components/ui/sonner";
import { createRootRoute, Outlet } from "@tanstack/react-router";
// import PdfViewer from "@/components/pdf-viewer";

export const Route = createRootRoute({
  component: () => (
    <ThemeProvider defaultTheme="system" storageKey="vite-ui-theme">
      <Outlet />
      {/* <PdfViewer file={null} /> */}
      <Toaster position="top-right" richColors closeButton />
    </ThemeProvider>
  ),
});
