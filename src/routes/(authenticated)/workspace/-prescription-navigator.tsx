import type { PrescriptionStatus } from "@/api/storage";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Eye,
  EyeOff,
  Loader2,
  type LucideIcon,
  X,
} from "lucide-react";
import { useWorkspace } from "./-context";

const prescriptionStatusColor: Record<PrescriptionStatus, string> = {
  notReviewed:
    "!border-yellow-600 dark:!border-yellow-200 !text-yellow-600 dark:!text-yellow-200",
  reviewed: "",
  success:
    "!border-green-600 dark:!border-green-200 !text-green-600 dark:!text-green-200",
  failed: "!border-destructive !text-destructive",
};

const prescriptionStatusIcon: Record<PrescriptionStatus, LucideIcon> = {
  notReviewed: EyeOff,
  reviewed: Eye,
  success: Check,
  failed: X,
};

export default function PrescriptionNavigator() {
  const { state, dispatch, prescription } = useWorkspace();

  return (
    <div className="flex h-full w-full items-center gap-2 overflow-x-auto">
      <Button
        variant={"secondary"}
        disabled={prescription === null || state.currentIndex === 0}
        onClick={() => dispatch({ type: "PREV" })}
      >
        <ChevronLeft className="m-0" />
        Previous
      </Button>
      <Select
        value={state.currentIndex.toString()}
        onValueChange={(value) =>
          dispatch({ type: "NAVIGATE", index: parseInt(value) })
        }
      >
        <SelectTrigger
          disabled={prescription === null}
          className={cn(
            "!bg-background w-full",
            prescription && prescriptionStatusColor[prescription.status],
          )}
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {state.prescriptions.map((prescription, index) => (
            <SelectItem
              className={prescriptionStatusColor[prescription.status]}
              key={`${prescription.title}-${index}`}
              value={index.toString()}
            >
              {(() => {
                const Icon = prescriptionStatusIcon[prescription.status];
                return (
                  <Icon
                    className={prescriptionStatusColor[prescription.status]}
                  />
                );
              })()}
              {prescription.title}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <span className="font-bold text-xl">
        {Math.min(state.prescriptions.length, state.currentIndex + 1)}/
        {state.prescriptions.length}
      </span>
      {(state.isLoadingPrescriptions ||
        state.isAddingPrescriptions ||
        state.isScanningPrescriptions) && <Loader2 className="animate-spin" />}
      <Button
        disabled={
          prescription === null ||
          state.currentIndex === state.prescriptions.length - 1
        }
        onClick={() => dispatch({ type: "NEXT" })}
      >
        Next
        <ChevronRight />
      </Button>
    </div>
  );
}
