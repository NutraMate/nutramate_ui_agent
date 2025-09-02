import { check } from "@tauri-apps/plugin-updater";
import { info, error } from "@tauri-apps/plugin-log";
import { useAuthStore } from "@/stores/auth";
import { useNavigate } from "@tanstack/react-router";
import { ask } from "@tauri-apps/plugin-dialog";

export default function useUpdate() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const navigate = useNavigate();

  return async () => {
    try {
      info("Checking for updates...");

      const update = await check({
        headers: { Authorization: `Bearer ${accessToken}` },
      });

      if (!update) {
        return;
      }

      info(`Update found: ${update.version}`);

      const pressedYes = await ask(
        "A new software version is available. Would you like to update now?",
        {
          title: "Update Available",
          kind: "info",
          cancelLabel: "No",
          okLabel: "Yes, Update",
        },
      );

      if (!pressedYes) {
        return;
      }

      await navigate({ to: "/settings", search: { tabIndex: 0 } });
    } catch (err) {
      error(`Failed to check for updates: ${err}`);
      console.error(err);
    }
  };
}
