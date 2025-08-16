import { Checkbox } from "@/components/ui/checkbox";
import { useId, useState, useEffect, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { downloadWork } from "@/api/agent";
import { useSettingsStore } from "@/stores/settings-store";
import { usePendingOverlay } from "./pending-overlay";
import { toast } from "sonner";
import { AgentError } from "@/api/errors";
import { error } from "@tauri-apps/plugin-log";
import { Popover, PopoverContent, PopoverTrigger } from "./ui/popover";

interface InboundLoaderProps {
  workName?: string;
  onBeforeLoad?: () => Promise<void>;
  onLoaded?: (workName: string) => Promise<void>;
  children: ReactNode;
}

export default function InboundLoader({
  workName,
  onBeforeLoad,
  onLoaded,
  children,
}: InboundLoaderProps) {
  const { dispatch } = usePendingOverlay();
  const defaultDeleteInbound = useSettingsStore(
    (state) => state.defaultValues.deleteInbound,
  );
  const [inboundCount, setInboundCount] = useState(1);
  const [deleteInbound, setDeleteInbound] = useState(false);

  const deleteInboundId = useId();

  useEffect(() => {
    setDeleteInbound(defaultDeleteInbound);
  }, [defaultDeleteInbound]);

  async function loadInbound(all: boolean) {
    let count: number | undefined;
    if (!all) {
      count = inboundCount;
    }

    dispatch({ type: "setShowPendingOverlay", value: true });

    try {
      await onBeforeLoad?.();
    } catch (e) {
      dispatch({
        type: "setShowPendingOverlay",
        value: false,
      });
      throw e;
    }

    try {
      const name = await downloadWork({
        workName,
        inboundCount: count,
        deleteInbound,
      });

      toast.success(`Inbound prescriptions has been loaded successfully.`);

      onLoaded?.(name);
    } catch (e) {
      if (e instanceof AgentError) {
        toast.error(e.message);
        throw e;
      }
      toast.error(`Something went wrong while loading inbound prescriptions.`);
      error(`Downloading inbound prescriptions failed: ${e}`);
      throw e;
    } finally {
      dispatch({
        type: "setShowPendingOverlay",
        value: false,
      });
    }
  }

  return (
    <Popover
      onOpenChange={(open) => !open && setDeleteInbound(defaultDeleteInbound)}
    >
      <PopoverTrigger asChild>{children}</PopoverTrigger>
      <PopoverContent className="flex flex-col justify-center gap-6">
        <div className="flex gap-2">
          <Label htmlFor={deleteInboundId}>Delete Inbound</Label>
          <Checkbox
            id={deleteInboundId}
            checked={deleteInbound}
            onCheckedChange={(value) => setDeleteInbound(!!value)}
          />
        </div>

        <div className="flex flex-col gap-2">
          <Label>Number of Prescriptions</Label>
          <Input
            min="1"
            type="number"
            value={inboundCount.toString()}
            onInput={(e) => {
              if (e.currentTarget.value === "") {
                e.currentTarget.value = "1";
              }

              let value = Math.floor(e.currentTarget.valueAsNumber);
              if (value < 1) {
                value = 1;
              }
              setInboundCount(value);
            }}
          />
        </div>

        <div className="flex flex-col gap-2">
          <Button onClick={async () => await loadInbound(false)}>
            {inboundCount} Prescriptions
          </Button>
          <Button onClick={async () => await loadInbound(true)}>
            All Prescriptions
          </Button>
        </div>
      </PopoverContent>
    </Popover>
  );
}
