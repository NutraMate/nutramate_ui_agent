import { ThemeProvider } from "@/components/theme-provider";
import { Toaster } from "@/components/ui/sonner";
import { createRootRoute, Outlet } from "@tanstack/react-router";
// import PdfViewer from "@/components/pdf-viewer";
// import pdf from "./2508.11752v1.pdf";

export const Route = createRootRoute({
  component: () => (
    <ThemeProvider defaultTheme="system" storageKey="vite-ui-theme">
      <Outlet />
      {/* <PdfViewer file={pdf} /> */}
      <Toaster position="top-right" richColors closeButton />
    </ThemeProvider>
  ),
});
