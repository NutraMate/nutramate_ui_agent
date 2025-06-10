"use client";

import { init } from "@/app/actions/rpc";
import { ErrorBoundary } from "react-error-boundary";
import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { Logo } from "@/images";
import { AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";

function Init() {
  const router = useRouter();
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const response = await fetch("http://localhost:8000/client-id", {
          method: "GET",
          signal: AbortSignal.timeout(1000),
        });

        if (!response.ok) {
          throw new Error("Failed to fetch client ID");
        }

        const json = await response.json();
        const clientId = json.client_id;

        if (clientId === undefined) {
          throw new Error("Client ID not found in response");
        }

        await init(clientId);
        router.push("/");
      } catch (e: unknown) {
        setError(e instanceof Error ? e : new Error(JSON.stringify(e)));
      }
    })();
  }, [router]);

  if (error) {
    throw error;
  }

  return (
    <div className="flex h-screen w-screen flex-col items-center justify-center">
      <Logo className="max-w-md" />
      <Loader2 className="size-12 animate-spin text-primary" />
    </div>
  );
}

export default function Page() {
  return (
    <ErrorBoundary
      fallbackRender={({ resetErrorBoundary }) => (
        <div className="flex min-h-screen min-w-screen flex-col items-center justify-center bg-background p-4">
          <AlertCircle className="mb-6 size-12 text-amber-500" />

          <h1 className="mb-4 font-bold text-3xl tracking-tight md:text-4xl">
            Desktop App Not Found
          </h1>

          <p className="mx-auto mb-8 max-w-lg text-pretty text-center text-foreground/80 text-lg leading-relaxed">
            We couldn't find the NutraMate desktop app. Please check that it's
            running in the background.
          </p>

          <Button size="lg" className="font-bold" onClick={resetErrorBoundary}>
            Try again
          </Button>
        </div>
      )}
    >
      <Init />
    </ErrorBoundary>
  );
}
