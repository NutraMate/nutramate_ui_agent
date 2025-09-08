import { useAuthStore } from "@/stores/auth";
import { getVersion } from "@tauri-apps/api/app";
import { check, type Update } from "@tauri-apps/plugin-updater";
import { useEffect, useState } from "react";
import { Section } from ".";
import { Check, Download, Loader2 } from "lucide-react";
import { Separator } from "@/components/ui/separator";
import { format } from "date-fns";
import Markdown from "react-markdown";
import DownloadProgress from "@/components/download-progress";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function SoftwareUpdate() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [isChecking, setIsChecking] = useState(false);
  const [isFailed, setIsFailed] = useState(false);
  const [update, setUpdate] = useState<Update | null>(null);
  const [currentVersion, setCurrentVersion] = useState<string | null>(null);

  const [downloadProgress, setDownloadProgress] = useState(0);
  const [downloadProgressTotal, setDownloadProgressTotal] = useState(0);

  useEffect(() => {
    setIsChecking(true);
    (async () => {
      try {
        const update = await check({
          headers: { Authorization: `Bearer ${accessToken}` },
        });
        setUpdate(update);

        if (update === null) {
          setCurrentVersion(await getVersion());
        }
      } catch (e) {
        setIsFailed(true);
        throw e;
      } finally {
        setIsChecking(false);
      }
    })();

    return () => {
      setIsChecking(false);
      setIsFailed(false);
      setUpdate(null);
    };
  }, [accessToken]);

  return (
    <Section
      title="Software Update"
      description="Keep NutraMate up to date with the latest features and security improvements."
    >
      <div className="flex items-center justify-center">
        {isFailed ? (
          "Something went wrong while checking for updates"
        ) : isChecking ? (
          <div className="flex flex-col items-center">
            <Loader2 className="animate-spin" />
            Checking for Updates...
          </div>
        ) : update ? (
          <div className="flex w-full flex-col gap-4">
            <div className="flex gap-24">
              <div>
                <p>Current Version</p>
                <p className="font-bold text-sm">v{update.currentVersion}</p>
              </div>
              <div>
                <p>New Version</p>
                <p className="font-bold text-sm">v{update.version}</p>
              </div>
            </div>
            <Separator />
            <div className="flex flex-col gap-1">
              <p className="font-semibold">What's New in v{update.version}</p>
              {update.date && (
                <p className="text-muted-foreground text-xs">
                  Released on{" "}
                  <time dateTime={update.date}>
                    {format(update.date, "MMMM d, yyyy")}
                  </time>
                </p>
              )}
            </div>
            <article className="prose dark:prose-invert max-w-full rounded-lg border-1 bg-muted p-2">
              <Markdown>{update.body}</Markdown>
            </article>
            {downloadProgress > 0 && downloadProgressTotal > 0 && (
              <DownloadProgress
                progress={downloadProgress}
                total={downloadProgressTotal}
              />
            )}
            <Separator />
            <Button
              className="w-full"
              disabled={downloadProgress > 0}
              onClick={async () => {
                try {
                  await update.downloadAndInstall((event) => {
                    switch (event.event) {
                      case "Started":
                        setDownloadProgressTotal(event.data.contentLength ?? 0);
                        return;
                      case "Progress":
                        setDownloadProgress(
                          (prev) => prev + event.data.chunkLength,
                        );
                        return;
                    }
                  });
                } catch (e) {
                  toast.error(
                    "Something went wrong while downloading the update. Please try again later.",
                  );
                  throw e;
                }
              }}
            >
              {downloadProgress > 0 ? (
                <Loader2 className="animate-spin" />
              ) : (
                <Download />
              )}
              Update and Restart
            </Button>
          </div>
        ) : (
          <div className="flex flex-col items-center">
            <Check className="size-12" />
            <p className="font-semibold">NutraMate is up to date</p>
            <p className="text-muted-foreground text-sm">v{currentVersion}</p>
          </div>
        )}
      </div>
    </Section>
  );
}
