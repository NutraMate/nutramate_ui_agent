import { StrictMode, useEffect } from "react";
import ReactDOM from "react-dom/client";
import { getAllWindows } from "@tauri-apps/api/window";
import { RouterProvider, createRouter } from "@tanstack/react-router";
import "./globals.css";

// Import the generated route tree
import { routeTree } from "./routeTree.gen";

// Create a new router instance
const router = createRouter({ routeTree });

// Register the router instance for type safety
declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}

let isLoaded = false;

function SplashWindowHandler() {
  useEffect(() => {
    (async () => {
      if (isLoaded) {
        return;
      }

      const windows = await getAllWindows();

      for (const window of windows) {
        switch (window.label) {
          case "main":
            window.show();
            break;
          case "splash":
            window.close();
            break;
        }
      }
    })();
    return () => {
      isLoaded = true;
    };
  }, []);
  return null;
}

// Render the app
const rootElement = document.getElementById("root") as HTMLElement;
if (!rootElement.innerHTML) {
  const root = ReactDOM.createRoot(rootElement);
  root.render(
    <StrictMode>
      <SplashWindowHandler />
      <RouterProvider router={router} />
    </StrictMode>,
  );
}
