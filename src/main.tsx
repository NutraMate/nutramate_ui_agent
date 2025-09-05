import { StrictMode, useEffect } from "react";
import ReactDOM from "react-dom/client";
import { getAllWindows } from "@tauri-apps/api/window";
import { RouterProvider, createRouter } from "@tanstack/react-router";
import "./globals.css";
import { VITE_SENTRY_DSN } from "./utils/env";

// Import the generated route tree
import { routeTree } from "./routeTree.gen";
import { error } from "@tauri-apps/plugin-log";

import * as Sentry from "@sentry/react";

// Create a new router instance
const router = createRouter({ routeTree });

Sentry.init({
  dsn: VITE_SENTRY_DSN,
  environment: import.meta.env.DEV ? "development" : "production",
  integrations: [
    Sentry.browserTracingIntegration(),
    Sentry.captureConsoleIntegration(),
    Sentry.zodErrorsIntegration(),
    Sentry.tanstackRouterBrowserTracingIntegration(router),
  ],
  tracesSampleRate: 1.0,
  profilesSampleRate: 1.0,
  sendDefaultPii: true,
});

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

function errorHandler(event: ErrorEvent) {
  error(`${event.message}`);
}

window.addEventListener("error", errorHandler, { once: true });

function unhandledRejectionHandler(event: PromiseRejectionEvent) {
  error(`Uncaught (in promise) ${JSON.stringify(event.reason)}`);
}

window.addEventListener("unhandledrejection", unhandledRejectionHandler, {
  once: true,
});

// Render the app
const rootElement = document.getElementById("root") as HTMLElement;
if (!rootElement.innerHTML) {
  const root = ReactDOM.createRoot(rootElement, {
    onUncaughtError: Sentry.reactErrorHandler(),
    onCaughtError: Sentry.reactErrorHandler(),
    onRecoverableError: Sentry.reactErrorHandler(),
  });
  root.render(
    <StrictMode>
      <SplashWindowHandler />
      <RouterProvider router={router} />
    </StrictMode>,
  );
}
