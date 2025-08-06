import { check, type Update } from "@tauri-apps/plugin-updater";
import { relaunch } from "@tauri-apps/plugin-process";
import { useEffect, useMemo, useReducer } from "react";
import { info, error } from "@tauri-apps/plugin-log";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { AlertDialogAction } from "@radix-ui/react-alert-dialog";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/store/auth-store";

interface State {
  update: Update | null;
  status:
    | "checking"
    | "available"
    | "downloading"
    | "downloaded"
    | "error"
    | "no-update";
  downloaded: number;
  contentLength: number | null;
  error: string | null;
}

type Action =
  | { type: "SET_CHECKING" }
  | { type: "SET_AVAILABLE"; payload: Update }
  | { type: "SET_NO_UPDATE" }
  | { type: "SET_DOWNLOADING"; payload: { contentLength: number } }
  | { type: "SET_DOWNLOAD_PROGRESS"; payload: { chunkLength: number } }
  | { type: "SET_DOWNLOADED" }
  | { type: "SET_ERROR"; payload: string }
  | { type: "RESET" };

const initialState: State = {
  update: null,
  status: "checking",
  downloaded: 0,
  contentLength: null,
  error: null,
};

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "SET_CHECKING":
      return { ...state, status: "checking", error: null };

    case "SET_AVAILABLE":
      return { ...state, status: "available", update: action.payload };

    case "SET_NO_UPDATE":
      return { ...state, status: "no-update", update: null };

    case "SET_DOWNLOADING":
      return {
        ...state,
        status: "downloading",
        contentLength: action.payload.contentLength,
        downloaded: 0,
      };

    case "SET_DOWNLOAD_PROGRESS":
      return {
        ...state,
        downloaded: state.downloaded + action.payload.chunkLength,
      };

    case "SET_DOWNLOADED":
      return { ...state, status: "downloaded" };

    case "SET_ERROR":
      return { ...state, status: "error", error: action.payload };

    case "RESET":
      return { ...initialState };

    default:
      return state;
  }
}

export default function Updater() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const accessToken = useAuthStore((state) => state.accessToken);

  const downloadProgress = useMemo(
    () => (state.downloaded / (state.contentLength ?? 1)) * 100,
    [state.downloaded, state.contentLength],
  );

  function handleError(errorMessage: string) {
    error(`Update error: ${errorMessage}`);
    dispatch({ type: "SET_ERROR", payload: errorMessage });
  }

  async function checkForUpdates() {
    try {
      dispatch({ type: "SET_CHECKING" });
      info("Checking for updates...");

      const update = await check({
        headers: { Authorization: `Bearer ${accessToken}` },
      });

      if (update) {
        info(`Update found: ${update.version} (${update.date})`);
        dispatch({ type: "SET_AVAILABLE", payload: update });
      } else {
        info("No updates available");
        dispatch({ type: "SET_NO_UPDATE" });
      }
    } catch (err) {
      error(`Failed to check for updates: ${err}`);
      console.error(err);
    }
  }

  async function downloadUpdate() {
    if (!state.update) {
      error("Update object cannot be null while downloading");
      handleError("Update object cannot be null while downloading");
      return;
    }

    try {
      info("Starting update download...");
      await state.update.download(async (event) => {
        switch (event.event) {
          case "Started":
            dispatch({
              type: "SET_DOWNLOADING",
              payload: { contentLength: event.data.contentLength ?? 0 },
            });
            break;

          case "Progress":
            dispatch({
              type: "SET_DOWNLOAD_PROGRESS",
              payload: { chunkLength: event.data.chunkLength },
            });
            break;

          case "Finished":
            dispatch({ type: "SET_DOWNLOADED" });
            info("Download finished, ready to install");
            break;
        }
      });
    } catch (err) {
      handleError(
        err instanceof Error ? err.message : "Failed to download update",
      );
    }
  }

  async function installUpdate() {
    if (!state.update) {
      handleError("Update object is null");
      return;
    }

    try {
      info("Installing update...");

      await state.update.install();
      info("Update installed successfully, restarting...");
      await relaunch();
    } catch (err) {
      handleError(
        err instanceof Error ? err.message : "Failed to install update",
      );
    }
  }

  async function handleDismissDownload() {
    dispatch({ type: "SET_NO_UPDATE" });
  }

  async function handleRetry() {
    downloadUpdate();
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only run on mount
  useEffect(() => {
    checkForUpdates();
  }, []);

  return (
    <>
      {/* Download Confirmation Dialog */}
      <AlertDialog open={state.status === "available"}>
        <AlertDialogContent>
          <AlertDialogTitle>Update Available</AlertDialogTitle>

          <AlertDialogDescription>
            <div className="space-y-2">
              <p>
                A new version ({state.update?.version}) is available. Would you
                like to download it?
              </p>

              {state.update && (
                <div className="text-muted-foreground text-sm">
                  {state.update.body && (
                    <div className="mt-2">
                      <p className="font-medium">Release Notes:</p>
                      <p className="whitespace-pre-wrap">{state.update.body}</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          </AlertDialogDescription>

          <AlertDialogFooter>
            <AlertDialogCancel onClick={handleDismissDownload}>
              No
            </AlertDialogCancel>
            <AlertDialogAction asChild>
              <Button onClick={downloadUpdate}>Download</Button>
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Installation Dialog */}
      <AlertDialog
        open={state.status === "downloading" || state.status === "downloaded"}
      >
        <AlertDialogContent>
          <AlertDialogTitle>
            {state.status === "downloading"
              ? "Downloading Update"
              : "Ready to Install"}
          </AlertDialogTitle>

          <AlertDialogDescription>
            <div className="space-y-4">
              {state.status === "downloading" && (
                <>
                  <p>Downloading update... Please wait.</p>
                  {state.contentLength && (
                    <>
                      <Progress value={downloadProgress} />
                      <p className="mt-1 text-muted-foreground text-sm">
                        {downloadProgress.toFixed(1)}% -{" "}
                        {(state.downloaded / 1024 / 1024).toFixed(1)} MB /{" "}
                        {(state.contentLength / 1024 / 1024).toFixed(1)} MB
                      </p>
                    </>
                  )}
                </>
              )}

              {state.status === "downloaded" && (
                <p>
                  Update downloaded successfully. Once pressed OK, the program
                  will be closed and install the update.
                </p>
              )}
            </div>
          </AlertDialogDescription>

          {state.status === "downloaded" && (
            <AlertDialogFooter>
              <AlertDialogAction>
                <AlertDialogAction asChild>
                  <Button onClick={installUpdate}>OK</Button>
                </AlertDialogAction>
              </AlertDialogAction>
            </AlertDialogFooter>
          )}
        </AlertDialogContent>
      </AlertDialog>

      {/* Error Dialog */}
      <AlertDialog open={state.status === "error"}>
        <AlertDialogContent>
          <AlertDialogTitle>Update Failed</AlertDialogTitle>

          <AlertDialogDescription>
            Update failed: {state.error}
          </AlertDialogDescription>

          <AlertDialogFooter className="flex justify-end space-x-2">
            <AlertDialogCancel onClick={handleDismissDownload}>
              Dismiss
            </AlertDialogCancel>
            <AlertDialogAction onClick={handleRetry} asChild>
              <Button>Retry</Button>
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
