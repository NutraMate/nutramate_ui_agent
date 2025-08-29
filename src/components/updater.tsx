import { check } from "@tauri-apps/plugin-updater";
import { useEffect, useState } from "react";
import { info, error } from "@tauri-apps/plugin-log";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogTitle,
  AlertDialogAction,
} from "@/components/ui/alert-dialog";
import { useAuthStore } from "@/stores/auth";
import { useNavigate } from "@tanstack/react-router";

export default function Updater() {
  const [isOpen, setIsOpen] = useState(false);
  const accessToken = useAuthStore((state) => state.accessToken);
  const navigate = useNavigate();

  async function checkForUpdates() {
    try {
      info("Checking for updates...");

      const update = await check({
        headers: { Authorization: `Bearer ${accessToken}` },
      });

      if (!update) {
        return;
      }

      info(`Update found: ${update.version} (${update.date})`);
      setIsOpen(true);
    } catch (err) {
      error(`Failed to check for updates: ${err}`);
      console.error(err);
    }
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only run on mount
  useEffect(() => {
    checkForUpdates();
  }, []);

  return (
    <AlertDialog open={isOpen}>
      <AlertDialogContent>
        <AlertDialogTitle>Update Available</AlertDialogTitle>

        <AlertDialogDescription>
          A new software version is available.
        </AlertDialogDescription>

        <AlertDialogFooter>
          <AlertDialogCancel onClick={() => setIsOpen(false)}>
            Dismiss
          </AlertDialogCancel>
          <AlertDialogAction
            onClick={async () => {
              setIsOpen(false);
              await navigate({ to: "/settings", search: { tabIndex: 0 } });
            }}
          >
            Update
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
