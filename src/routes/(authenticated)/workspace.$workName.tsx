import { createFileRoute } from "@tanstack/react-router";
import PrescriptionUploader from "@/components/prescription-uploader";
import { getCurrentWindow } from "@tauri-apps/api/window";

import {
  type AdjudicationDecision,
  adjudicationDecisionOptions,
  AdjudicationDecisionSchema,
  clearWork,
  deletePrescription,
  type Doctor,
  extractPrescription,
  loadPrescriptions,
  type Medicine,
  MedicineSchema,
  MedicineSelectionSchema,
  type MedicineStatus,
  MedicineStatusSchema,
  type Patient,
  type Prescription,
  type PrescriptionStatus,
  savePrescription,
} from "@/api/storage";
import { toast } from "sonner";
import { error, warn } from "@tauri-apps/plugin-log";
import {
  type ComponentProps,
  createContext,
  type Dispatch,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useReducer,
  useRef,
  useState,
} from "react";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import ErrorInput from "@/components/error-input";
import { Skeleton as BaseSkeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import Toggle from "@/components/toggle";
import { Progress } from "@/components/ui/progress";
import { exit } from "@tauri-apps/plugin-process";
import {
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  Eye,
  EyeClosed,
  FileUp,
  Loader2,
  type LucideIcon,
  Pill,
  Plus,
  RotateCcw,
  Stethoscope,
  Trash2,
  UserRound,
  X,
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  HoverCard,
  HoverCardContent,
  HoverCardTrigger,
} from "@/components/ui/hover-card";
import { Separator } from "@/components/ui/separator";
import { readBytes } from "@/api/file-system";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Tooltip, TooltipContent } from "@/components/ui/tooltip";
import { TooltipTrigger } from "@radix-ui/react-tooltip";
import { upload } from "@/api/agent";
import { AgentError } from "@/api/errors";
import { usePendingOverlay } from "@/components/pending-overlay";

export const Route = createFileRoute("/(authenticated)/workspace/$workName")({
  component: Page,
});

type State = {
  prescriptions: Prescription[];
  adjudicationDecision: AdjudicationDecision;
  currentIndex: number;
  currentMedicineIndex: number;
  isAddingPrescriptions: boolean;
  showSkeleton: boolean;
};

type Action =
  | { type: "add"; prescription: Prescription }
  | { type: "createMedicine" }
  | { type: "update"; prescription: Prescription }
  | { type: "updateMedicine"; medicine: Medicine }
  | { type: "delete" }
  | { type: "deleteAll" }
  | { type: "deleteMedicine"; index: number }
  | { type: "reset" }
  | { type: "save" }
  | { type: "prev" }
  | { type: "prevMedicine" }
  | { type: "next" }
  | { type: "nextMedicine" }
  | { type: "navigate"; index: number }
  | { type: "setAdjudicationDecision"; value: AdjudicationDecision }
  | { type: "setIsAddingPrescriptions"; value: boolean }
  | { type: "setShowSkeleton"; value: boolean };

const initialState: State = {
  prescriptions: [],
  adjudicationDecision: adjudicationDecisionOptions[0],
  currentIndex: 0,
  currentMedicineIndex: 0,
  isAddingPrescriptions: true,
  showSkeleton: true,
};

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "add":
      return {
        ...state,
        prescriptions: [...state.prescriptions, action.prescription],
      };
    case "createMedicine":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...state.prescriptions[state.currentIndex],
            "Medicine-Details": [
              ...state.prescriptions[state.currentIndex]["Medicine-Details"],
              MedicineSchema.parse({
                BrandName: "New Rx",
                isReviewed:
                  state.prescriptions[state.currentIndex]["Medicine-Details"]
                    .length === 0,
              }),
            ],
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
      };
    case "update":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          action.prescription,
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
      };
    case "updateMedicine":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...state.prescriptions[state.currentIndex],
            "Medicine-Details": [
              ...state.prescriptions[state.currentIndex][
                "Medicine-Details"
              ].slice(0, state.currentMedicineIndex),
              action.medicine,
              ...state.prescriptions[state.currentIndex][
                "Medicine-Details"
              ].slice(state.currentMedicineIndex + 1),
            ],
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
      };
    case "delete": {
      const newPrescriptions = [
        ...state.prescriptions.slice(0, state.currentIndex),
        ...state.prescriptions.slice(state.currentIndex + 1),
      ];

      if (newPrescriptions.length === 0) {
        return {
          ...state,
          prescriptions: [],
          currentIndex: 0,
        };
      }

      const newCurrentIndex = Math.min(
        state.currentIndex,
        newPrescriptions.length - 1,
      );

      const updatedPrescription = {
        ...newPrescriptions[newCurrentIndex],
        status:
          newPrescriptions[newCurrentIndex].status === "notReviewed"
            ? "reviewed"
            : newPrescriptions[newCurrentIndex].status,
      };

      newPrescriptions[newCurrentIndex] = updatedPrescription;

      return {
        ...state,
        prescriptions: newPrescriptions,
        currentIndex: newCurrentIndex,
        currentMedicineIndex: 0,
      };
    }
    case "deleteAll":
      return { ...initialState, isAddingPrescriptions: false };
    case "deleteMedicine": {
      const newMedicines: Medicine[] = [
        ...state.prescriptions[state.currentIndex]["Medicine-Details"].slice(
          0,
          action.index,
        ),
        ...state.prescriptions[state.currentIndex]["Medicine-Details"].slice(
          action.index + 1,
        ),
      ];
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...state.prescriptions[state.currentIndex],
            "Medicine-Details": newMedicines,
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
        currentMedicineIndex: Math.max(
          0,
          Math.min(
            newMedicines.length - 1,
            state.currentMedicineIndex < action.index
              ? state.currentMedicineIndex
              : state.currentMedicineIndex - 1,
          ),
        ),
      };
    }
    case "reset":
      return { ...initialState };
    case "prev": {
      if (state.currentIndex === 0) {
        warn("Cannot navigate before the first prescription");
        return state;
      }
      const prevIndex = state.currentIndex - 1;
      const prescription = {
        ...state.prescriptions[prevIndex],
        status:
          state.prescriptions[prevIndex].status === "notReviewed"
            ? "reviewed"
            : state.prescriptions[prevIndex].status,
      };

      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, prevIndex),
          prescription,
          ...state.prescriptions.slice(prevIndex + 1),
        ],
        currentIndex: prevIndex,
        currentMedicineIndex: 0,
      };
    }
    case "prevMedicine": {
      if (state.currentMedicineIndex === 0) {
        warn("Cannot navigate before the first medicine");
        return state;
      }
      const currentPrescription = state.prescriptions[state.currentIndex];
      const prevIndex = state.currentMedicineIndex - 1;
      const prevMedicine: Medicine = {
        ...currentPrescription["Medicine-Details"][prevIndex],
        isReviewed: true,
      };
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...currentPrescription,
            "Medicine-Details": [
              ...currentPrescription["Medicine-Details"].slice(0, prevIndex),
              prevMedicine,
              ...currentPrescription["Medicine-Details"].slice(prevIndex + 1),
            ],
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
        currentMedicineIndex: prevIndex,
      };
    }
    case "next": {
      if (state.currentIndex === state.prescriptions.length - 1) {
        warn("Cannot navigate past the last prescription");
        return state;
      }
      const nextIndex = state.currentIndex + 1;
      const prescription = {
        ...state.prescriptions[nextIndex],
        status:
          state.prescriptions[nextIndex].status === "notReviewed"
            ? "reviewed"
            : state.prescriptions[nextIndex].status,
      };

      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, nextIndex),
          prescription,
          ...state.prescriptions.slice(nextIndex + 1),
        ],
        currentIndex: nextIndex,
        currentMedicineIndex: 0,
      };
    }
    case "nextMedicine": {
      const currentPrescription = state.prescriptions[state.currentIndex];

      if (
        state.currentMedicineIndex ===
        currentPrescription["Medicine-Details"].length - 1
      ) {
        warn("Cannot navigate past the last medicine");
        return state;
      }
      const nextIndex = state.currentMedicineIndex + 1;
      const nextMedicine: Medicine = {
        ...currentPrescription["Medicine-Details"][nextIndex],
        isReviewed: true,
      };
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...currentPrescription,
            "Medicine-Details": [
              ...currentPrescription["Medicine-Details"].slice(0, nextIndex),
              nextMedicine,
              ...currentPrescription["Medicine-Details"].slice(nextIndex + 1),
            ],
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
        currentMedicineIndex: nextIndex,
      };
    }
    case "navigate":
      if (action.index < 0 || action.index >= state.prescriptions.length) {
        error(
          `Cannot navigate to index '${action.index}' for '${state.prescriptions.length}' prescriptions`,
        );
        return state;
      }
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, action.index),
          {
            ...state.prescriptions[action.index],
            status:
              state.prescriptions[action.index].status === "notReviewed"
                ? "reviewed"
                : state.prescriptions[action.index].status,
          },
          ...state.prescriptions.slice(action.index + 1),
        ],
        currentIndex: action.index,
      };
    case "setAdjudicationDecision":
      return { ...state, adjudicationDecision: action.value };
    case "setIsAddingPrescriptions":
      return { ...state, isAddingPrescriptions: action.value };
    case "setShowSkeleton":
      return { ...state, showSkeleton: action.value };
  }
  return state;
}

const PageContext = createContext<{
  state: State;
  prescription: Prescription | null;
  medicine: Medicine | null;
  dispatch: Dispatch<Action>;
  save: (prescription: Prescription) => Promise<void>;
} | null>(null);

function PageProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  const prescription = useMemo(
    () => (state.showSkeleton ? null : state.prescriptions[state.currentIndex]),
    [state.showSkeleton, state.prescriptions, state.currentIndex],
  );
  const medicine = useMemo(
    () =>
      state.showSkeleton
        ? null
        : state.prescriptions[state.currentIndex]?.["Medicine-Details"]?.[
            state.currentMedicineIndex
          ],
    [
      state.showSkeleton,
      state.prescriptions,
      state.currentIndex,
      state.currentMedicineIndex,
    ],
  );
  const save = useCallback(
    async (prescription: Prescription) => {
      await savePrescription({
        ...prescription,
        "Adjudication-Decision": state.adjudicationDecision,
      });
    },
    [state.adjudicationDecision],
  );
  return (
    <PageContext.Provider
      value={{
        state,
        dispatch,
        prescription,
        medicine,
        save,
      }}
    >
      {children}
    </PageContext.Provider>
  );
}

function usePage() {
  const context = useContext(PageContext);
  if (context === null) {
    throw new Error("usePage must be used inside PageProvider");
  }
  return context;
}

function Skeleton() {
  return <BaseSkeleton className="h-9 w-full" />;
}

interface LabelInputProps extends ComponentProps<typeof ErrorInput> {
  inputClassName?: string;
  label?: string;
}

function Input({
  className,
  inputClassName,
  label,
  ...props
}: LabelInputProps) {
  const { state } = usePage();

  return (
    <div className={cn("flex w-full items-center gap-2", className)}>
      {label && <span className="text-nowrap">{label}</span>}
      {state.showSkeleton ? (
        <Skeleton />
      ) : (
        <ErrorInput
          className={cn("!bg-background min-w-[100px]", inputClassName)}
          {...props}
        />
      )}
    </div>
  );
}

function Page() {
  return (
    <PageProvider>
      <WorkSpace />
    </PageProvider>
  );
}

function PdfViewer() {
  const { prescription } = usePage();
  const [src, setSrc] = useState<string | undefined>(undefined);

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only re-execute when Image-Path changes
  useEffect(() => {
    if (prescription === null) {
      setSrc(undefined);
      return;
    }

    let url: string | null = null;
    let cancelled = false;

    (async () => {
      url = URL.createObjectURL(
        new Blob([await readBytes(prescription["Image-Path"])], {
          type: "application/pdf",
        }),
      );
      if (!cancelled) {
        setSrc(`${url}#view=FitH`);
      }
    })();

    return () => {
      cancelled = true;
      if (url !== null) {
        URL.revokeObjectURL(url);
      }
    };
  }, [prescription?.["Image-Path"]]);

  return (
    <iframe title="PDF Viewer" src={src} className="h-full w-full rounded" />
  );
}

function PatientInput() {
  const { dispatch, prescription } = usePage();
  const patient =
    prescription === null ? null : prescription["Patient-Details"];

  function update<K extends keyof Patient>(key: K, value: Patient[K]) {
    if (prescription === null) {
      throw new Error(
        "Cannot update patient when the first prescription is loading.",
      );
    }

    dispatch({
      type: "update",
      prescription: {
        ...prescription,
        "Patient-Details": {
          ...prescription["Patient-Details"],
          [key]: value,
        },
      },
    });
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <UserRound />
        <h3 className="font-semibold text-lg">Patient</h3>
      </div>
      <div className="flex gap-6">
        <Input
          className="basis-2/5"
          label="First Name"
          value={patient?.["First-Name"]}
          required
          onChange={(e) => {
            update("First-Name", e.target.value);
          }}
        />
        <Input
          className="basis-2/5"
          label="Last Name"
          value={patient?.["Last-Name"]}
          required
          onChange={(e) => {
            update("Last-Name", e.target.value);
          }}
        />
        <Input
          className="basis-1/5"
          label="PHN"
          value={patient?.PHN}
          required
          onChange={(e) => {
            update("PHN", e.target.value);
          }}
        />
      </div>
    </div>
  );
}

function DoctorInput() {
  const { state, dispatch, prescription } = usePage();
  const doctor = prescription === null ? null : prescription["Doctor-Details"];

  function update<K extends keyof Doctor>(key: K, value: Doctor[K]) {
    if (prescription === null) {
      throw new Error(
        "Cannot update doctor when the first prescription is loading.",
      );
    }
    dispatch({
      type: "update",
      prescription: {
        ...state.prescriptions[state.currentIndex],
        "Doctor-Details": {
          ...state.prescriptions[state.currentIndex]["Doctor-Details"],
          [key]: value,
        },
      },
    });
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <Stethoscope />
        <h3 className="font-semibold text-lg">Doctor</h3>
      </div>
      <div className="flex gap-6">
        <Input
          label={"First Name"}
          value={doctor?.["First-Name"]}
          required
          onChange={(e) => {
            update("First-Name", e.target.value);
          }}
        />
        <Input
          label={"Last Name"}
          value={doctor?.["Last-Name"]}
          required
          onChange={(e) => {
            update("Last-Name", e.target.value);
          }}
        />
      </div>
    </div>
  );
}

function MedicineTargetInput() {
  const { dispatch, medicine } = usePage();
  const genericId = useId();
  const brandId = useId();
  const patientRegularBrandId = useId();

  function update<K extends keyof Medicine>(key: K, value: Medicine[K]) {
    if (medicine === null) {
      throw new Error(
        "Cannot update medicine when the first prescription is loading.",
      );
    }
    dispatch({
      type: "updateMedicine",
      medicine: MedicineSchema.parse({
        ...medicine,
        [key]: value,
      }),
    });
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="grid grid-cols-[auto_1fr_auto_1fr] items-center gap-2">
        <span>Drug Name</span>
        <Input
          placeholder="Drug Name"
          value={medicine?.GenericName}
          onChange={(e) => update("GenericName", e.target.value)}
        />
        <span className="ml-6">Rx Name</span>
        <Input
          placeholder="Rx Name"
          value={medicine?.BrandName}
          onChange={(e) => update("BrandName", e.target.value)}
        />
        <span className="text-nowrap">Select By</span>
        <RadioGroup
          className="col-span-3 flex gap-4 text-nowrap"
          value={medicine?.SelectBy ?? "Generic"}
          disabled={!medicine}
          onValueChange={(value) =>
            update("SelectBy", MedicineSelectionSchema.parse(value))
          }
        >
          <div className="flex gap-2">
            <RadioGroupItem value="Generic" id={genericId} />
            <Label htmlFor={genericId}>Generic</Label>
          </div>
          <div className="flex gap-2">
            <RadioGroupItem value="Brand" id={brandId} />
            <Label htmlFor={brandId}>Brand (Highest Cost)</Label>
          </div>
          <div className="flex gap-2">
            <RadioGroupItem
              value="Patient's Regular Brand"
              disabled
              id={patientRegularBrandId}
            />
            <Label htmlFor={patientRegularBrandId}>
              Patient's Regular Brand
            </Label>
          </div>
        </RadioGroup>
        <span>Strength</span>
        <Input
          placeholder="Strength"
          value={medicine?.Strength}
          onChange={(e) => update("Strength", e.target.value)}
        />
        <span className="text-right">Form</span>
        <Input
          placeholder="Form"
          value={medicine?.Form}
          onChange={(e) => update("Form", e.target.value)}
        />
      </div>
    </div>
  );
}

function MedicineDetailsInput() {
  const { state, dispatch, medicine } = usePage();
  const authQuantity = useMemo(() => {
    if (!medicine) {
      return 0;
    }
    return medicine.Quantity * (medicine.Refills + 1);
  }, [medicine]);

  function update<K extends keyof Medicine>(key: K, value: Medicine[K]) {
    if (medicine === null) {
      throw new Error(
        "Cannot update medicine when the first prescription is loading.",
      );
    }

    dispatch({
      type: "updateMedicine",
      medicine: {
        ...medicine,
        [key]: value,
      },
    });
  }

  function updateMultiple(changes: Partial<Medicine>) {
    if (medicine === null) {
      throw new Error(
        "Cannot update medicine when the first prescription is loading.",
      );
    }

    dispatch({
      type: "updateMedicine",
      medicine: {
        ...medicine,
        ...changes,
      },
    });
  }

  return (
    <div className="grid grid-cols-[auto_1fr_auto_1fr_auto_1fr] items-center gap-2">
      <span>Sig</span>
      <Input
        className="col-span-5"
        placeholder="Sig"
        value={medicine?.["Sig-Instruction"]}
        required
        onChange={(e) => update("Sig-Instruction", e.target.value)}
      />
      <span>Disp Qty</span>
      <Input
        placeholder="Disp Qty"
        type="number"
        min="0"
        value={medicine?.Quantity}
        onChange={(e) =>
          update("Quantity", e.target.value === "" ? 0 : e.target.valueAsNumber)
        }
      />
      <div className="ml-3">
        <span className="mr-5 font-bold">+</span>
        <span>Refills</span>
      </div>
      <Input
        placeholder="Refills"
        type="number"
        min="0"
        value={medicine?.Refills}
        onChange={(e) =>
          update("Refills", e.target.value === "" ? 0 : e.target.valueAsNumber)
        }
      />
      <div className="ml-3 text-nowrap">
        <span className="mr-5 font-bold">=</span>
        <span>Auth Qty</span>
      </div>
      <Input placeholder="Auth Qty" value={authQuantity} readOnly />
      <span>Days Supply</span>
      <Input
        placeholder="Days"
        type="number"
        min="0"
        value={medicine?.Days}
        required
        onChange={(e) =>
          update("Days", e.target.value === "" ? 0 : parseInt(e.target.value))
        }
      />
      <span className="text-right">Route</span>
      <Input
        placeholder="Route"
        value={medicine?.Route}
        onChange={(e) => update("Route", e.target.value)}
      />
      <span className="text-right">Rx Status</span>
      {state.showSkeleton ? (
        <Skeleton />
      ) : (
        <Select
          value={medicine?.["Rx-Status"]}
          onValueChange={(value) =>
            update("Rx-Status", value as MedicineStatus)
          }
        >
          <SelectTrigger className="!bg-background w-full">
            <SelectValue placeholder="Rx Status" />
          </SelectTrigger>
          <SelectContent>
            {MedicineStatusSchema.options.map((option) => (
              <SelectItem key={option} value={option}>
                {option}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
      <span>Additional Action</span>
      <Input
        className="col-span-3"
        placeholder="Additional Action"
        value={!medicine?.Additional_Action ? " " : medicine.Additional_Action}
        readOnly
      />
      <div className="col-span-2 ml-3 flex gap-2">
        <Toggle
          disabled={state.showSkeleton}
          checked={medicine?.Special_Case}
          onClick={() => {
            const newSpecialCase = !medicine?.Special_Case;
            updateMultiple({
              Special_Case: newSpecialCase,
              Disp_In_Pack_Size:
                (newSpecialCase && medicine?.Disp_In_Pack_Size) || false,
            });
          }}
        >
          Special Case
        </Toggle>
        {medicine?.Special_Case && (
          <Toggle
            disabled={state.showSkeleton}
            checked={medicine?.Disp_In_Pack_Size}
            onClick={() =>
              update("Disp_In_Pack_Size", !medicine?.Disp_In_Pack_Size)
            }
          >
            Pack Size
          </Toggle>
        )}
      </div>
    </div>
  );
}

function MedicineNavigator() {
  const { state, dispatch, prescription } = usePage();

  return (
    <div className="flex w-full items-center gap-2">
      <Button
        variant="secondary"
        disabled={prescription === null || state.currentMedicineIndex === 0}
        onClick={() => dispatch({ type: "prevMedicine" })}
      >
        <ChevronLeft />
        Previous
      </Button>
      <Progress
        className="min-w-32"
        value={
          prescription === null
            ? undefined
            : ((state.currentMedicineIndex + 1) /
                prescription["Medicine-Details"].length) *
              100
        }
      />
      <span className="font-bold text-lg">
        {prescription === null ? 0 : state.currentMedicineIndex + 1}/
        {prescription === null ? 0 : prescription["Medicine-Details"].length}
      </span>
      <Button
        disabled={
          prescription === null ||
          state.currentMedicineIndex ===
            prescription["Medicine-Details"].length - 1
        }
        onClick={() => dispatch({ type: "nextMedicine" })}
      >
        Next
        <ChevronRight />
      </Button>
    </div>
  );
}

function MedicineInput() {
  const { state, dispatch, prescription, medicine } = usePage();

  return (
    <div className="flex flex-col">
      {prescription === null || prescription["Medicine-Details"].length > 0 ? (
        <div className="">
          <div className="overflow-x-auto bg-green-300/40 p-4 dark:bg-green-700/40">
            <div className="mb-2 flex items-center justify-between gap-10">
              <div className="flex items-center gap-2">
                <Pill />
                <span className="text-nowrap font-bold text-xl">
                  Rx #{medicine === null ? 0 : state.currentMedicineIndex + 1}
                </span>
              </div>

              <div>
                <div className="flex items-center gap-2 font-bold text-xl">
                  <span className="text-nowrap">Total Rx:</span>
                  <Input
                    className="size-9"
                    inputClassName="min-w-none"
                    readOnly
                    value={
                      prescription === null
                        ? 0
                        : prescription["Medicine-Details"].length
                    }
                  />
                  <Button
                    variant="secondary"
                    disabled={state.showSkeleton}
                    onClick={() =>
                      dispatch({
                        type: "createMedicine",
                      })
                    }
                  >
                    <Plus />
                    Add
                  </Button>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button disabled={state.showSkeleton} variant="secondary">
                        <Trash2 />
                        Delete
                        <ChevronDown />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent>
                      <DropdownMenuLabel>
                        Select medicine to delete
                      </DropdownMenuLabel>
                      <DropdownMenuSeparator />
                      {prescription === null
                        ? undefined
                        : prescription["Medicine-Details"].map((m, i) => (
                            <DropdownMenuItem
                              variant="destructive"
                              key={`${m.Name}-${i}`}
                              onClick={() =>
                                dispatch({ type: "deleteMedicine", index: i })
                              }
                            >
                              <Trash2 />
                              {`Rx #${i + 1} - ${m.Name || "Unknown"}`}
                            </DropdownMenuItem>
                          ))}
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </div>
            </div>
            <MedicineTargetInput />
          </div>
          <div className="overflow-x-auto bg-gray-300/40 p-4 dark:bg-gray-700/40">
            <MedicineDetailsInput />
          </div>
          <div className="overflow-x-auto bg-green-300/40 p-4 dark:bg-green-700/40">
            <MedicineNavigator />
          </div>
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center gap-4 overflow-x-auto bg-green-300/40 p-4 dark:bg-green-700/40">
          <div className="flex flex-col items-center gap-2">
            <Pill />
            <span className="text-nowrap font-bold text-xl">No Medicines</span>
          </div>
          <Button
            size="lg"
            variant="secondary"
            onClick={() => dispatch({ type: "createMedicine" })}
          >
            <Plus /> <span>Add First Medicine</span>
          </Button>
        </div>
      )}
    </div>
  );
}

const prescriptionStatusColor: Record<PrescriptionStatus, string> = {
  notReviewed:
    "!border-yellow-600 dark:!border-yellow-200 !text-yellow-600 dark:!text-yellow-200",
  reviewed: "",
  success:
    "!border-green-600 dark:!border-green-200 !text-green-600 dark:!text-green-200",
  failed: "!border-destructive !text-destructive",
};

const prescriptionStatusIcon: Record<PrescriptionStatus, LucideIcon> = {
  notReviewed: EyeClosed,
  reviewed: Eye,
  success: Check,
  failed: X,
};

function PrescriptionNavigator() {
  const { state, dispatch, prescription } = usePage();

  return (
    <div className="flex w-full items-center gap-2 overflow-x-auto">
      <Button
        variant={"secondary"}
        disabled={prescription === null || state.currentIndex === 0}
        onClick={() => dispatch({ type: "prev" })}
      >
        <ChevronLeft className="m-0" />
        Previous
      </Button>
      <Select
        value={state.currentIndex.toString()}
        onValueChange={(value) =>
          dispatch({ type: "navigate", index: parseInt(value) })
        }
      >
        <SelectTrigger
          disabled={prescription === null}
          className={cn(
            "!bg-background w-full",
            prescription && prescriptionStatusColor[prescription.status],
          )}
        >
          <SelectValue placeholder="Select a Prescription" />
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
      {state.isAddingPrescriptions && <Loader2 className="animate-spin" />}
      <Button
        disabled={
          prescription === null ||
          state.currentIndex === state.prescriptions.length - 1
        }
        onClick={() => dispatch({ type: "next" })}
      >
        Next
        <ChevronRight />
      </Button>
    </div>
  );
}

function areRequiredFieldsFilled(prescription: Prescription) {
  return (
    !!prescription["Patient-Details"]["First-Name"] &&
    !!prescription["Patient-Details"]["Last-Name"] &&
    !!prescription["Patient-Details"].PHN &&
    !!prescription["Doctor-Details"]["First-Name"] &&
    !!prescription["Doctor-Details"]["Last-Name"] &&
    prescription["Medicine-Details"]
      .map((m) => !!m["Sig-Instruction"])
      .every(Boolean)
  );
}

function AdjudicationDecisionController() {
  const { state, dispatch, prescription } = usePage();

  if (adjudicationDecisionOptions.length < 2) {
    return null;
  }

  return (
    <RadioGroup
      disabled={state.showSkeleton}
      className="flex gap-8"
      value={prescription?.["Adjudication-Decision"]}
      onValueChange={(value) =>
        dispatch({
          type: "setAdjudicationDecision",
          value: AdjudicationDecisionSchema.parse(value),
        })
      }
    >
      {adjudicationDecisionOptions.map((option) => (
        <div key={option} className="flex items-center gap-2">
          <RadioGroupItem value={option} id={option} />
          <Label className="text-nowrap" htmlFor={option}>
            {option}
          </Label>
        </div>
      ))}
    </RadioGroup>
  );
}

function SubmitController() {
  const { state, dispatch, prescription, save } = usePage();
  const { dispatch: overlayDispatch } = usePendingOverlay();
  const [continueOnFailure, setContinueOnFailure] = useState(true);

  const missingRequiredFieldMessages = useMemo(
    () =>
      state.prescriptions.map((prescription) =>
        areRequiredFieldsFilled(prescription)
          ? null
          : `Prescription '${prescription.title}' has missing required fields`,
      ),
    [state.prescriptions],
  );

  const medicineNotReviewedMessages = useMemo(
    () =>
      state.prescriptions.map((p) => {
        if (p["Medicine-Details"].some((m) => !m.isReviewed)) {
          return `Prescription '${p.title}' has medicines that have not been reviewed.`;
        }
        return null;
      }),
    [state.prescriptions],
  );

  const disabledReasons = useMemo(
    () =>
      state.prescriptions.map(
        (_, i) =>
          missingRequiredFieldMessages[i] ||
          medicineNotReviewedMessages[i] ||
          null,
      ),
    [
      missingRequiredFieldMessages,
      medicineNotReviewedMessages,
      state.prescriptions,
    ],
  );

  const allDisabledReason = useMemo(
    () => disabledReasons.find(Boolean) || null,
    [disabledReasons],
  );

  const notSubmittedDisableReason = useMemo(() => {
    if (
      state.prescriptions
        .map((p) => p.status === "success" || p.status === "failed")
        .every(Boolean)
    ) {
      return "All prescriptions have been submitted.";
    }
    return allDisabledReason;
  }, [state.prescriptions, allDisabledReason]);

  const failedDisabledReason = useMemo(() => {
    if (state.prescriptions.map((p) => p.status !== "failed").every(Boolean)) {
      return "There are no prescriptions that have failed to submit.";
    }
    return allDisabledReason;
  }, [state.prescriptions, allDisabledReason]);

  async function submit(index: number) {
    if (prescription === null) {
      throw new Error("Cannot submit when the first prescription is loading.");
    }

    if (index < 0 || index > state.prescriptions.length - 1) {
      throw new Error(
        `Index out of bounds: ${index} for length ${state.prescriptions.length}`,
      );
    }

    overlayDispatch({
      type: "setShowPendingOverlay",
      value: true,
    });

    dispatch({ type: "navigate", index });

    const p = state.prescriptions[index];
    const promise = save(p);
    toast.promise(promise, {
      loading: "Saving prescription...",
      error: `Something went wrong while saving prescription '${state.prescriptions[index].title}'.`,
    });

    try {
      await promise;
    } catch (e) {
      overlayDispatch({
        type: "setShowPendingOverlay",
        value: false,
      });
      error(`Saving prescription failed: ${e}`);
      throw e;
    }

    try {
      await upload(p);
    } catch (e) {
      dispatch({
        type: "update",
        prescription: { ...p, status: "failed", agentError: `${e}` },
      });

      if (e instanceof AgentError) {
        toast.error(e.message);
        throw e;
      }
      toast.error(
        `Something went wrong while submitting prescription '${state.prescriptions[index].title}'.`,
      );
      error(
        `Prescription submission failed for '${state.prescriptions[index].title}': ${e}`,
      );
      throw e;
    } finally {
      overlayDispatch({
        type: "setShowPendingOverlay",
        value: false,
      });
    }
    dispatch({
      type: "update",
      prescription: { ...p, status: "success", agentError: null },
    });
    toast.success(
      `Successfully submitted prescription '${state.prescriptions[index].title}'.`,
    );
  }

  return (
    <div className="flex flex-shrink-0 justify-end">
      <div className="flex items-center gap-2">
        <span className="text-nowrap">Start Over</span>
        <Checkbox
          disabled={state.showSkeleton}
          checked={!!prescription?.startOver}
          onCheckedChange={(value) => {
            if (prescription === null) {
              throw new Error(
                "Cannot update startOver when the first prescription is loading.",
              );
            }
            dispatch({
              type: "update",
              prescription: {
                ...prescription,
                startOver: !!value,
              },
            });
          }}
        />
        <Tooltip>
          <TooltipTrigger asChild>
            <span>
              <Button
                disabled={
                  state.showSkeleton || !!disabledReasons?.[state.currentIndex]
                }
                onClick={async () => {
                  if (prescription === null) {
                    throw new Error(
                      "Cannot submit when the first prescription is loading.",
                    );
                  }
                  await submit(state.currentIndex);
                }}
              >
                <FileUp />
                Submit
              </Button>
            </span>
          </TooltipTrigger>
          {prescription && disabledReasons?.[state.currentIndex] && (
            <TooltipContent>
              {disabledReasons[state.currentIndex]}
            </TooltipContent>
          )}
        </Tooltip>

        {prescription?.agentError && (
          <HoverCard>
            <HoverCardTrigger asChild>
              <CircleAlert className="text-destructive" />
            </HoverCardTrigger>
            <HoverCardContent className="w-80">
              {prescription?.agentError}
            </HoverCardContent>
          </HoverCard>
        )}
      </div>

      {state.prescriptions.length > 1 && (
        <div className="ml-8 flex items-center gap-2">
          <span className="text-nowrap">Continue On Failure</span>
          <Checkbox
            disabled={state.showSkeleton}
            checked={continueOnFailure}
            onCheckedChange={(value) => setContinueOnFailure(!!value)}
          />
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button disabled={state.isAddingPrescriptions}>
                <FileUp className="text-inherit" />
                Submit Multiple
                <ChevronDown />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>
                    <DropdownMenuItem
                      disabled={!!notSubmittedDisableReason}
                      onClick={async () => {
                        for (let i = 0; i < state.prescriptions.length; i++) {
                          const p = state.prescriptions[i];
                          if (p.status === "failed" || p.status === "success") {
                            continue;
                          }
                          try {
                            await submit(i);
                          } catch (e) {
                            console.error(e);
                            if (!continueOnFailure) {
                              return;
                            }
                          }
                        }
                      }}
                    >
                      <FileUp />
                      Not Submitted
                    </DropdownMenuItem>
                  </span>
                </TooltipTrigger>
                {notSubmittedDisableReason && (
                  <TooltipContent>{notSubmittedDisableReason}</TooltipContent>
                )}
              </Tooltip>

              <Tooltip>
                <TooltipTrigger asChild>
                  <span>
                    <DropdownMenuItem
                      disabled={!!failedDisabledReason}
                      onClick={async () => {
                        for (let i = 0; i < state.prescriptions.length; i++) {
                          const p = state.prescriptions[i];
                          if (p.status !== "failed") {
                            continue;
                          }
                          try {
                            await submit(i);
                          } catch (e) {
                            console.error(e);
                            if (!continueOnFailure) {
                              return;
                            }
                          }
                        }
                      }}
                    >
                      <FileUp />
                      Failed
                    </DropdownMenuItem>
                  </span>
                </TooltipTrigger>
                {failedDisabledReason && (
                  <TooltipContent>{failedDisabledReason}</TooltipContent>
                )}
              </Tooltip>

              <Tooltip>
                <TooltipTrigger asChild>
                  <span>
                    <DropdownMenuItem
                      disabled={!!allDisabledReason}
                      onClick={async () => {
                        for (let i = 0; i < state.prescriptions.length; i++) {
                          try {
                            await submit(i);
                          } catch (e) {
                            console.error(e);
                            if (!continueOnFailure) {
                              return;
                            }
                          }
                        }
                      }}
                    >
                      <FileUp />
                      All
                    </DropdownMenuItem>
                  </span>
                </TooltipTrigger>
                {allDisabledReason && (
                  <TooltipContent>{allDisabledReason}</TooltipContent>
                )}
              </Tooltip>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      )}
    </div>
  );
}

function PrescriptionController() {
  const { workName } = Route.useParams();
  const { state, prescription, dispatch } = usePage();

  return (
    <div className="overflow-x-auto">
      <div className="flex min-w-max flex-col gap-4">
        <div className="flex w-full justify-between gap-4">
          <div className="flex flex-shrink-0 gap-2">
            <Popover>
              <PopoverTrigger asChild>
                <Button disabled={state.showSkeleton} variant="secondary">
                  <Plus />
                  <span>Add Prescriptions</span>
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-full">
                <PrescriptionUploader
                  onDrop={async (files) => {
                    dispatch({ type: "setIsAddingPrescriptions", value: true });

                    for (const file of files) {
                      const prescription = await extractPrescription(
                        file,
                        workName,
                      );

                      dispatch({ type: "add", prescription });
                    }
                    dispatch({
                      type: "setIsAddingPrescriptions",
                      value: false,
                    });
                  }}
                />
              </PopoverContent>
            </Popover>

            <DropdownMenu>
              <DropdownMenuTrigger asChild disabled={prescription === null}>
                <Button variant="secondary">
                  <RotateCcw />
                  <span>Extract Again</span>
                  <ChevronDown />
                </Button>
              </DropdownMenuTrigger>

              <DropdownMenuContent>
                <DropdownMenuItem
                  onClick={async () => {
                    if (prescription === null) {
                      throw new Error(
                        "Cannot extract again while the first prescription is loading.",
                      );
                    }

                    dispatch({
                      type: "setShowSkeleton",
                      value: true,
                    });

                    const bytes = await readBytes(
                      state.prescriptions[state.currentIndex]["Image-Path"],
                    );
                    const newPrescription = await extractPrescription(
                      new File([bytes], prescription.name),
                      workName,
                      { reExtract: true },
                    );

                    dispatch({
                      type: "update",
                      prescription: { ...newPrescription, status: "reviewed" },
                    });
                    dispatch({
                      type: "setShowSkeleton",
                      value: false,
                    });
                  }}
                >
                  <RotateCcw className="text-inherit" />
                  {prescription?.title}
                </DropdownMenuItem>
                <DropdownMenuItem
                  onClick={async () => {
                    const prescriptions = [...state.prescriptions];

                    dispatch({
                      type: "setShowSkeleton",
                      value: true,
                    });

                    dispatch({
                      type: "reset",
                    });

                    let i = 0;
                    for (const p of prescriptions) {
                      const bytes = await readBytes(p["Image-Path"]);

                      let newPrescription: Prescription;
                      try {
                        newPrescription = {
                          ...(await extractPrescription(
                            new File([bytes], p.name),
                            workName,
                            { reExtract: true },
                          )),
                          status: i === 0 ? "reviewed" : "notReviewed",
                        };
                      } catch (e) {
                        console.error(e);
                        newPrescription = p;
                      }

                      dispatch({
                        type: "add",
                        prescription: newPrescription,
                      });

                      if (i === 0) {
                        dispatch({
                          type: "setShowSkeleton",
                          value: false,
                        });
                      }
                      i++;
                    }

                    dispatch({
                      type: "setIsAddingPrescriptions",
                      value: false,
                    });
                  }}
                >
                  <RotateCcw className="text-inherit" />
                  All
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            <DropdownMenu>
              <DropdownMenuTrigger asChild disabled={prescription === null}>
                <Button variant="secondary">
                  <Trash2 />
                  <span>Delete Prescription</span>
                  <ChevronDown />
                </Button>
              </DropdownMenuTrigger>

              <DropdownMenuContent>
                <DropdownMenuItem
                  variant="destructive"
                  onClick={() => {
                    if (prescription === null) {
                      throw new Error(
                        "Cannot delete prescription while the first prescription is loading.",
                      );
                    }
                    deletePrescription(prescription);
                    dispatch({ type: "delete" });
                  }}
                >
                  <Trash2 />
                  {prescription?.title}
                </DropdownMenuItem>
                <DropdownMenuItem
                  variant="destructive"
                  onClick={async () => {
                    await clearWork(workName);

                    dispatch({ type: "deleteAll" });
                  }}
                >
                  <Trash2 />
                  All
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          <div className="flex flex-shrink-0 justify-end">
            <AdjudicationDecisionController />
          </div>
        </div>

        <div className="flex w-full justify-between gap-4">
          <div className="flex min-w-1/2 flex-shrink-0">
            <PrescriptionNavigator />
          </div>
          <SubmitController />
        </div>
      </div>
    </div>
  );
}

function WorkSpace() {
  const { workName } = Route.useParams();
  const { state, dispatch, save } = usePage();
  const prescriptionsRef = useRef<Prescription[]>(state.prescriptions);
  const [isSaveDialogOpen, setIsSaveDialogOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  // keep track of the latest prescriptions so we can save them when leaving the page
  useEffect(() => {
    prescriptionsRef.current = state.prescriptions;
  }, [state.prescriptions]);

  useEffect(() => {
    const unlistenPromise = getCurrentWindow().listen(
      "tauri://close-requested",
      () => setIsSaveDialogOpen(true),
    );

    return () => {
      unlistenPromise.then((unlisten) => unlisten());
    };
  }, []);

  // save prescriptions when leaving the page
  useEffect(() => {
    return () => {
      const promises = [];
      for (const prescription of prescriptionsRef.current) {
        promises.push(
          save(prescription).catch((e) => {
            error(`Failed to save ${prescription.title}: ${e}`);
            console.error(e);
            throw e;
          }),
        );
      }

      toast.promise(Promise.all(promises), {
        loading: "Saving prescriptions...",
        error: "Something went wrong while saving prescriptions.",
      });
    };
  }, [save]);

  // load prescriptions
  useEffect(() => {
    let isCancelled = false;
    dispatch({ type: "setIsAddingPrescriptions", value: true });

    (async () => {
      let isShowingSkeleton = true;
      for await (const prescription of loadPrescriptions(workName)) {
        if (isCancelled) {
          return;
        }

        dispatch({
          type: "add",
          prescription,
        });

        if (isShowingSkeleton) {
          dispatch({ type: "setShowSkeleton", value: false });
          isShowingSkeleton = false;
        }
      }
      dispatch({ type: "setIsAddingPrescriptions", value: false });
    })().catch((e) => {
      error(`Failed to load prescriptions: ${e}`);
      console.error(e);
      toast.error("Something went wrong while loading prescriptions.");
    });

    return () => {
      isCancelled = true;
      dispatch({ type: "reset" });
    };
  }, [dispatch, workName]);

  return (
    <div className="flex h-full w-full flex-col transition-colors duration-300">
      <AlertDialog open={isSaveDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Save Changes?</AlertDialogTitle>
            <AlertDialogDescription>
              {isSaving
                ? "Saving..."
                : "Do you want to save your changes before closing the application? Any unsaved changes will be lost."}
            </AlertDialogDescription>
          </AlertDialogHeader>
          {isSaving ? (
            <AlertDialogFooter>
              <AlertDialogAction onClick={() => exit(0)} asChild>
                <Button variant="destructive">Cancel Saving</Button>
              </AlertDialogAction>
            </AlertDialogFooter>
          ) : (
            <AlertDialogFooter>
              <AlertDialogCancel onClick={() => setIsSaveDialogOpen(false)}>
                Cancel
              </AlertDialogCancel>
              <AlertDialogAction onClick={() => exit(0)} asChild>
                <Button variant="destructive">No, Don't Save</Button>
              </AlertDialogAction>
              <AlertDialogAction
                onClick={async () => {
                  setIsSaving(true);
                  try {
                    for (const prescription of prescriptionsRef.current) {
                      await save(prescription);
                    }
                  } catch (e) {
                    error(`Failed to save prescription: ${e}`);
                    exit(1);
                  }
                  exit(0);
                }}
              >
                Yes, Save
              </AlertDialogAction>
            </AlertDialogFooter>
          )}
        </AlertDialogContent>
      </AlertDialog>
      {!state.isAddingPrescriptions && state.prescriptions.length === 0 ? (
        <PrescriptionUploader
          onDrop={async (files) => {
            dispatch({ type: "setShowSkeleton", value: true });
            dispatch({ type: "setIsAddingPrescriptions", value: true });
            let i = 0;
            for (const file of files) {
              const prescription = await extractPrescription(file, workName);
              dispatch({
                type: "add",
                prescription: {
                  ...prescription,
                  status: i === 0 ? "reviewed" : "notReviewed",
                },
              });
              if (i === 0) {
                dispatch({ type: "setShowSkeleton", value: false });
              }
              i++;
            }

            dispatch({ type: "setIsAddingPrescriptions", value: false });
          }}
        />
      ) : (
        <div className="flex flex-1 flex-col gap-4">
          <ResizablePanelGroup
            className="min-h-0 flex-1"
            direction="horizontal"
          >
            <ResizablePanel className="mr-2 flex flex-col gap-4 overflow-x-auto rounded">
              <PdfViewer />
            </ResizablePanel>
            <ResizableHandle />
            <ResizablePanel className="ml-2">
              <div className="overflow-x-auto rounded bg-yellow-300/40 p-4 dark:bg-yellow-700/40">
                <PatientInput />
              </div>
              <div className="overflow-x-auto rounded bg-pink-300/40 p-4 dark:bg-pink-700/40">
                <DoctorInput />
              </div>
              <div className="overflow-x-auto rounded">
                <MedicineInput />
              </div>
            </ResizablePanel>
          </ResizablePanelGroup>
          <Separator />
          <PrescriptionController />
        </div>
      )}
    </div>
  );
}
