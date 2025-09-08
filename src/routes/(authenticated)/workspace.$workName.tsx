import { createFileRoute } from "@tanstack/react-router";
import PrescriptionUploader from "@/components/prescription-uploader";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { send as sendTelemetry } from "@/api/telemetry";

import {
  type AdjudicationDecision,
  AdjudicationDecisionSchema,
  clearWork,
  deletePrescription,
  type Doctor,
  extractPrescription,
  getExtraction,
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
import { error, info, warn } from "@tauri-apps/plugin-log";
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
import BaseInput from "@/components/input";
import { Skeleton as BaseSkeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import { Progress } from "@/components/ui/progress";
import { exit } from "@tauri-apps/plugin-process";
import {
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  CircleX,
  Eye,
  EyeOff,
  FileUp,
  FolderUp,
  Loader2,
  type LucideIcon,
  Pencil,
  Pill,
  Plus,
  Printer,
  RotateCcw,
  Slash,
  Trash2,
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
import Checkbox from "@/components/checkbox";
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
import { readBytes, writeBytes } from "@/api/file-system";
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
import { AgentError, UnauthorizedError } from "@/api/errors";
import { usePendingOverlay } from "@/components/pending-overlay";
import { ScannerErrorSchema, useScanner } from "@/hooks/use-scanner";
import Dynamsoft from "dwt";
import { usePrescriptionStore } from "@/stores/prescription";
import { useSettingsStore } from "@/stores/settings";
import InboundLoader from "@/components/inbound-loader";
import { pdfDeletePages, pdfNumPages, pdfThumbnails } from "@/api/commands";
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerHeader,
  DrawerTitle,
  DrawerTrigger,
} from "@/components/ui/drawer";
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import { useAuthStore } from "@/stores/auth";
import { Badge } from "@/components/ui/badge";
import BaseAutocompleteInput from "@/components/autocomplete-input";
import {
  type SearchResult as MedicineSearchResult,
  search as searchMedicines,
  resolveForm as resolveMedicineForm,
} from "@/api/drug";
import {
  type SearchResult as DoctorSearchResult,
  search as searchDoctors,
} from "@/api/doctor";

const SEARCH_MIN_LENGTH = 3;

type WorkspaceSearch = {
  scan?: boolean;
};

export const Route = createFileRoute("/(authenticated)/workspace/$workName")({
  component: Page,
  validateSearch: (search): WorkspaceSearch => search,
  beforeLoad: ({ params }) => {
    usePrescriptionStore.getState().setWorkName(params.workName);
  },
  onLeave: () => {
    usePrescriptionStore.getState().clear();
  },
});

type State = {
  prescriptions: Prescription[];
  adjudicationDecision: AdjudicationDecision;
  currentIndex: number;
  currentMedicineIndex: number;
  isLoadingPrescriptions: boolean;
  isAddingPrescriptions: boolean;
  isScanningPrescriptions: boolean;
  showSkeleton: boolean;
};

type Action =
  | { type: "ADD"; prescription: Prescription }
  | { type: "CREATE_MEDICINE" }
  | { type: "UPDATE"; prescription: Prescription }
  | { type: "UPDATE_MEDICINE"; medicine: Medicine }
  | { type: "DELETE" }
  | { type: "DELETE_ALL" }
  | { type: "DELETE_MEDICINE"; index: number }
  | { type: "RESET" }
  | { type: "PREV" }
  | { type: "PREV_MEDICINE" }
  | { type: "NEXT" }
  | { type: "NEXT_MEDICINE" }
  | { type: "NAVIGATE"; index: number }
  | { type: "SET_ADJUDICATION_DECISION"; value: AdjudicationDecision }
  | { type: "SET_IS_LOADING_PRESCRIPTIONS"; value: boolean }
  | { type: "SET_IS_ADDING_PRESCRIPTIONS"; value: boolean }
  | { type: "SET_IS_SCANNING_PRESCRIPTIONS"; value: boolean }
  | { type: "SET_SHOW_SKELETON"; value: boolean };

const initialState: State = {
  prescriptions: [],
  adjudicationDecision: AdjudicationDecisionSchema.options[0],
  currentIndex: 0,
  currentMedicineIndex: 0,
  isLoadingPrescriptions: true,
  isAddingPrescriptions: false,
  isScanningPrescriptions: false,
  showSkeleton: true,
};

function applyDefaultValuesIfNotModified(prescription: Prescription) {
  const { defaultValues } = useSettingsStore.getState();

  return {
    ...prescription,
    "Medicine-Details": prescription["Medicine-Details"].map((m) => ({
      ...m,
      "Rx-Status": prescription.isModified
        ? m["Rx-Status"]
        : defaultValues.medicineStatus,
    })),
  };
}

function reducer(state: State, action: Action): State {
  const { defaultValues } = useSettingsStore.getState();

  switch (action.type) {
    case "ADD":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions,
          applyDefaultValuesIfNotModified(action.prescription),
        ],
        adjudicationDecision:
          state.prescriptions.length === 0
            ? defaultValues.adjudicationDecision
            : state.adjudicationDecision,
      };
    case "CREATE_MEDICINE":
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
                "Rx-Status": defaultValues.medicineStatus,
              }),
            ],
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
      };
    case "UPDATE":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...applyDefaultValuesIfNotModified(action.prescription),
            isModified: true,
          },
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
      };
    case "UPDATE_MEDICINE":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...state.prescriptions[state.currentIndex],
            isModified: true,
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
    case "DELETE": {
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
    case "DELETE_ALL":
      return { ...initialState, isLoadingPrescriptions: false };
    case "DELETE_MEDICINE": {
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
    case "RESET":
      return { ...initialState };
    case "PREV": {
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
    case "PREV_MEDICINE": {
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
    case "NEXT": {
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
    case "NEXT_MEDICINE": {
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
    case "NAVIGATE":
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
    case "SET_ADJUDICATION_DECISION":
      return { ...state, adjudicationDecision: action.value };
    case "SET_IS_LOADING_PRESCRIPTIONS":
      return { ...state, isLoadingPrescriptions: action.value };
    case "SET_IS_ADDING_PRESCRIPTIONS":
      return { ...state, isAddingPrescriptions: action.value };
    case "SET_IS_SCANNING_PRESCRIPTIONS":
      return { ...state, isScanningPrescriptions: action.value };
    case "SET_SHOW_SKELETON":
      return { ...state, showSkeleton: action.value };
  }
  return state;
}

const PageContext = createContext<{
  state: State;
  prescription: Prescription | null;
  medicine: Medicine | null;
  dispatch: Dispatch<Action>;
  load: () => Promise<void>;
  save: (prescription: Prescription) => Promise<void>;
  scan: () => Promise<void>;
} | null>(null);

function PageProvider({ children }: { children: React.ReactNode }) {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const defaultValues = useSettingsStore((state) => state.defaultValues);

  const [state, dispatch] = useReducer(reducer, initialState);
  const { scanner } = useScanner();
  const { workName } = Route.useParams();

  const prescription = useMemo(
    () =>
      state.showSkeleton
        ? null
        : state.prescriptions[state.currentIndex] || null,
    [state.showSkeleton, state.prescriptions, state.currentIndex],
  );

  const medicine = useMemo(
    () =>
      state.showSkeleton
        ? null
        : state.prescriptions[state.currentIndex]?.["Medicine-Details"]?.[
            state.currentMedicineIndex
          ] || null,
    [
      state.showSkeleton,
      state.prescriptions,
      state.currentIndex,
      state.currentMedicineIndex,
    ],
  );

  const load = useCallback(async () => {
    info(`Loading prescriptions for work '${workName}'...`);
    dispatch({ type: "SET_IS_LOADING_PRESCRIPTIONS", value: true });

    try {
      let isShowingSkeleton = true;
      for await (const prescription of loadPrescriptions(workName)) {
        dispatch({
          type: "ADD",
          prescription: {
            ...prescription,
            "Adjudication-Decision": prescription.isModified
              ? prescription["Adjudication-Decision"]
              : defaultValues.adjudicationDecision,
            "Medicine-Details": prescription["Medicine-Details"].map((m) => ({
              ...m,
              "Rx-Status": prescription.isModified
                ? m["Rx-Status"]
                : defaultValues.medicineStatus,
            })),
          },
        });

        if (isShowingSkeleton) {
          dispatch({ type: "SET_SHOW_SKELETON", value: false });
          isShowingSkeleton = false;
        }
      }
    } catch (e) {
      if (e instanceof UnauthorizedError) {
        await logout();
        return;
      }

      error(`Failed to load prescriptions: ${e}`);
      console.error(e);
      toast.error("Something went wrong while loading prescriptions.");
    } finally {
      dispatch({ type: "SET_IS_LOADING_PRESCRIPTIONS", value: false });
    }
  }, [workName, defaultValues, logout]);

  const save = useCallback(
    async (prescription: Prescription) => {
      try {
        await savePrescription({
          ...prescription,
          "Adjudication-Decision": state.adjudicationDecision,
        });
      } catch (e) {
        if (e instanceof UnauthorizedError) {
          await logout();
          return;
        }
      }
    },
    [state.adjudicationDecision, logout],
  );

  const scan = useCallback(async () => {
    if (!user) {
      throw new Error("Cannot scan when the user is not logged in.");
    }

    if (!scanner) {
      throw new Error("Cannot scan when the scanner is not initialized.");
    }

    const toastScanId = toast.loading("Scanning prescriptions...");

    if (state.prescriptions.length === 0) {
      dispatch({ type: "SET_SHOW_SKELETON", value: true });
    }
    dispatch({ type: "SET_IS_SCANNING_PRESCRIPTIONS", value: true });

    let numImages = 0;
    try {
      scanner.RemoveAllImages();

      await scanner.AcquireImageAsync({
        IfShowUI: false,
        IfDuplexEnabled: false,
      });

      numImages = scanner.HowManyImagesInBuffer;
      info(`Number of scanned images: ${numImages}`);

      if (numImages === 0) {
        toast.warning(
          "There were no papers in the scanner's automatic document feeder.",
          { id: toastScanId },
        );
        return;
      }

      toast.dismiss(toastScanId);
    } catch (e) {
      try {
        const err = ScannerErrorSchema.parse(e);
        switch (err.code) {
          case -1020:
            toast.error(
              "Paper jam detected in the selected scanner. Please clear the jam and try again",
              { id: toastScanId },
            );
            break;
          case -1023:
            toast.error("The selected scanner is offline. Is it turned on?", {
              id: toastScanId,
            });
            break;
          default:
            toast.error(err.message, { id: toastScanId });
            break;
        }
      } catch (e) {
        toast.error(`Something went wrong while scanning prescriptions`, {
          id: toastScanId,
        });
        throw e;
      } finally {
        dispatch({ type: "SET_SHOW_SKELETON", value: false });
        dispatch({ type: "SET_IS_SCANNING_PRESCRIPTIONS", value: false });
      }

      throw e;
    }

    const toastExtractId = toast.loading("Extracting prescriptions...");

    try {
      for (let i = 0; i < numImages; i++) {
        info(`Converting scanned image ${i} to blob...`);
        const imageBlob: Blob = await new Promise((resolve, reject) => {
          scanner.ConvertToBlob(
            [i],
            Dynamsoft.DWT.EnumDWT_ImageType.IT_JPG,
            (result) => {
              resolve(result);
            },
            (errorCode, errorString) => {
              reject(
                new Error(
                  `Failed to convert scanned image to blob. ${errorCode}: ${errorString}`,
                ),
              );
            },
          );
        });
        const imageFile = new File([imageBlob], `scanned-${i}.jpg`, {
          type: imageBlob.type,
        });
        const prescription = await extractPrescription(
          imageFile,
          workName,
          user,
        );
        dispatch({
          type: "ADD",
          prescription: {
            ...prescription,
            status:
              state.prescriptions.length === 0 && i === 0
                ? "reviewed"
                : "notReviewed",
          },
        });
        dispatch({ type: "SET_SHOW_SKELETON", value: false });
      }

      toast.dismiss(toastExtractId);
    } catch (e) {
      if (e instanceof UnauthorizedError) {
        await logout();
      }
    } finally {
      scanner.RemoveAllImages();
      dispatch({ type: "SET_SHOW_SKELETON", value: false });
      dispatch({
        type: "SET_IS_SCANNING_PRESCRIPTIONS",
        value: false,
      });
    }
  }, [user, scanner, workName, state.prescriptions.length, logout]);

  return (
    <PageContext.Provider
      value={{
        state,
        dispatch,
        prescription,
        medicine,
        load,
        save,
        scan,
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

interface InputProps extends ComponentProps<typeof BaseInput> {
  inputClassName?: string;
  label?: string;
}

function Input({ className, inputClassName, label, ...props }: InputProps) {
  const { state } = usePage();

  return (
    <div className={cn("flex w-full items-center gap-2", className)}>
      {label && <span className="text-nowrap">{label}</span>}
      {state.showSkeleton ? (
        <Skeleton />
      ) : (
        <BaseInput
          className={cn("!bg-background min-w-[100px]", inputClassName)}
          {...props}
        />
      )}
    </div>
  );
}

function AutocompleteInput({
  className,
  ...props
}: ComponentProps<typeof BaseAutocompleteInput>) {
  const { state } = usePage();

  if (state.showSkeleton) {
    return <Skeleton />;
  }

  return (
    <BaseAutocompleteInput
      className={cn("!bg-background min-w-[100px]", className)}
      {...props}
    />
  );
}

function Page() {
  return (
    <PageProvider>
      <WorkSpace />
    </PageProvider>
  );
}

interface PrescriptionAdderProps {
  onFiles: (files: File[]) => Promise<void>;
}

function PrescriptionAdder({ onFiles }: PrescriptionAdderProps) {
  const { workName } = Route.useParams();
  const { state, dispatch, load, scan, save } = usePage();
  const { isServiceInstalled } = useScanner();
  const selectedScannerIndex = useSettingsStore(
    (state) => state.selectedScannerIndex,
  );

  return (
    <div className="flex h-full w-full flex-col gap-2">
      <PrescriptionUploader
        onFiles={async (files) => {
          const toastId = toast.loading("Extracting prescriptions...");
          try {
            await onFiles(files);
          } catch (e) {
            toast.error(
              "Something went wrong while extracting prescriptions. Please try again.",
            );
            throw e;
          }
          toast.dismiss(toastId);
        }}
      />
      <div className="flex w-full gap-2">
        <Button
          variant="secondary"
          disabled={
            !isServiceInstalled ||
            selectedScannerIndex === null ||
            state.isScanningPrescriptions
          }
          onClick={async () => await scan()}
        >
          <Printer />
          Scan Prescriptions
        </Button>
        <InboundLoader
          workName={workName}
          onBeforeLoad={async () => {
            if (state.prescriptions.length === 0) {
              return;
            }

            const promise = Promise.all(
              state.prescriptions.map((prescription) => save(prescription)),
            );

            toast.promise(promise, {
              loading: "Saving Prescriptions...",
              error:
                "Something went wrong while saving prescriptions. Please try again later.",
            });
            await promise;
          }}
          onLoaded={async () => {
            dispatch({ type: "RESET" });
            toast.success(
              "Inbound prescriptions has been loaded successfully.",
            );
            await load();
          }}
        >
          <Button variant="secondary">
            <FolderUp />
            Load Inbound Prescriptions
            <ChevronDown />
          </Button>
        </InboundLoader>
      </div>
    </div>
  );
}

function PdfViewer() {
  const { prescription } = usePage();

  const [pdf, setPdf] = useState<Uint8Array | null>(null);
  const [numPages, setNumPages] = useState(0);
  const [thumbnailUrls, setThumbnailUrls] = useState<string[]>([]);

  const [isEditingPdf, setIsEditingPdf] = useState(false);

  const [selectedIndexes, setSelectedIndexes] = useState<Set<number>>(
    new Set(),
  );

  const [src, setSrc] = useState<string | undefined>(undefined);

  async function updateThumbnails(pdf: Uint8Array) {
    if (thumbnailUrls.length > 0) {
      thumbnailUrls.forEach(URL.revokeObjectURL);
      setThumbnailUrls([]);
    }

    const newUrls = (await pdfThumbnails(pdf)).map((thumbnail) =>
      URL.createObjectURL(new Blob([thumbnail], { type: "image/jpeg" })),
    );

    setThumbnailUrls(newUrls);
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only re-execute when Image-Path changes
  useEffect(() => {
    if (prescription === null) {
      return;
    }

    setPdf(null);

    (async () => {
      const pdf = await readBytes(prescription["Image-Path"]);
      setPdf(pdf);
      setNumPages(await pdfNumPages(pdf));
    })();
  }, [prescription?.["Image-Path"]]);

  useEffect(() => {
    if (pdf === null) {
      setSrc(undefined);
      return;
    }

    const url = URL.createObjectURL(
      new Blob([pdf], {
        type: "application/pdf",
      }),
    );
    setSrc(`${url}#view=FitH`);

    return () => {
      URL.revokeObjectURL(url);
    };
  }, [pdf]);

  return (
    <div className="group relative h-full w-full overflow-hidden rounded">
      <iframe title="PDF Viewer" src={src} className="h-full w-full" />
      <Drawer
        open={isEditingPdf || undefined}
        onOpenChange={async (open) => {
          if (!pdf) {
            throw new Error("Cannot edit PDF when it is not loaded.");
          }

          if (open) {
            await updateThumbnails(pdf);
            return;
          }

          thumbnailUrls.forEach(URL.revokeObjectURL);
          setThumbnailUrls([]);
        }}
      >
        <DrawerTrigger asChild>
          <Button
            disabled={!pdf}
            variant="secondary"
            className="absolute right-4 bottom-2 rounded opacity-0 shadow transition-opacity duration-200 group-hover:opacity-100"
          >
            <Pencil />
            Edit
          </Button>
        </DrawerTrigger>
        <DrawerContent className="flex flex-col gap-2 p-2">
          <DrawerHeader>
            <DrawerTitle>Select Pages to Delete</DrawerTitle>
            {/* We still need to include description for accessibility purposes */}
            <DrawerDescription className="hidden">
              Select the pages you want to delete.
            </DrawerDescription>
          </DrawerHeader>
          <ScrollArea>
            <div className="flex gap-2 rounded-lg border p-4">
              {Array.from({ length: numPages }).map((_, i) => (
                <button
                  disabled={isEditingPdf}
                  type="button"
                  key={`thumbnail_${i + 1}`}
                  className={cn(
                    "flex aspect-[calc(8.5/11)] h-48 w-auto transform cursor-pointer items-center justify-center rounded-lg border-2 p-1 transition-all duration-200 hover:scale-105",
                    selectedIndexes.has(i) && "ring-2 ring-primary",
                  )}
                  onClick={() => {
                    if (isEditingPdf) {
                      return;
                    }

                    const newIndexes = new Set(selectedIndexes);
                    if (selectedIndexes.has(i)) {
                      newIndexes.delete(i);
                    } else {
                      newIndexes.add(i);
                    }
                    setSelectedIndexes(newIndexes);
                  }}
                >
                  {thumbnailUrls[i] ? (
                    <img
                      alt={`Page ${i + 1} Thumbnail`}
                      src={thumbnailUrls[i]}
                    />
                  ) : (
                    <Loader2 className="animate-spin" />
                  )}
                </button>
              ))}
            </div>

            <ScrollBar orientation="horizontal" />
          </ScrollArea>

          <Button
            disabled={isEditingPdf || selectedIndexes.size === 0}
            variant="destructive"
            onClick={async () => {
              if (pdf === null || prescription === null) {
                throw new Error("Cannot delete pages when pdf is null.");
              }

              setIsEditingPdf(true);

              try {
                const newPdf = await pdfDeletePages(
                  pdf,
                  Array.from(selectedIndexes),
                );

                await writeBytes(prescription["Image-Path"], newPdf);

                setSelectedIndexes(new Set());
                setNumPages((prev) => prev - selectedIndexes.size);
                setPdf(newPdf);
                await updateThumbnails(newPdf);
              } catch (e) {
                toast.error("Something went wrong while deleting pages");
                throw e;
              } finally {
                setIsEditingPdf(false);
              }
            }}
          >
            <Trash2 />
            Delete
          </Button>
        </DrawerContent>
      </Drawer>
    </div>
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
      type: "UPDATE",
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
    <div className="flex gap-6">
      <Input
        className="basis-2/5"
        label="Patient First Name"
        value={patient?.["First-Name"]}
        required
        onChange={(e) => {
          update("First-Name", e.target.value);
        }}
      />
      <Input
        className="basis-2/5"
        label="Patient Last Name"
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
        onChange={(e) => {
          update("PHN", e.target.value);
        }}
      />
    </div>
  );
}

function DoctorInput() {
  const user = useAuthStore((state) => state.user);
  const { state, dispatch, prescription } = usePage();
  const doctor = prescription === null ? null : prescription["Doctor-Details"];

  const [searchResults, setSearchResults] = useState<DoctorSearchResult>([]);

  const firstNameChoices = useMemo(
    () =>
      searchResults.map((r) => ({
        label: `${r.firstName} ${r.lastName}`,
        value: r.firstName,
      })),
    [searchResults],
  );

  const lastNameChoices = useMemo(
    () =>
      searchResults.map((r) => ({
        label: `${r.firstName} ${r.lastName}`,
        value: r.lastName,
      })),
    [searchResults],
  );

  function update<K extends keyof Doctor>(key: K, value: Doctor[K]) {
    if (prescription === null) {
      throw new Error(
        "Cannot update doctor when the first prescription is loading.",
      );
    }
    dispatch({
      type: "UPDATE",
      prescription: {
        ...state.prescriptions[state.currentIndex],
        "Doctor-Details": {
          ...state.prescriptions[state.currentIndex]["Doctor-Details"],
          [key]: value,
        },
      },
    });
  }

  async function search() {
    if (!user) {
      throw new Error("Cannot search doctors when not logged in.");
    }

    if (!doctor) {
      throw new Error(
        "Cannot search doctor when the first prescription is loading.",
      );
    }

    try {
      const results = await searchDoctors(
        user,
        `${doctor["First-Name"]} ${doctor["Last-Name"]}`.trim(),
        {
          limit: 10,
        },
      );
      setSearchResults(results);
    } catch (e) {
      toast.error("Something went wrong while searching doctors.");
      throw e;
    }
  }

  function onDoctorChoice(_: unknown, index: number) {
    if (prescription === null) {
      throw new Error(
        "Cannot select doctor when the first prescription is loading.",
      );
    }
    const result = searchResults[index];

    dispatch({
      type: "UPDATE",
      prescription: {
        ...prescription,
        "Doctor-Details": {
          ...state.prescriptions[state.currentIndex]["Doctor-Details"],
          "First-Name": result.firstName,
          "Last-Name": result.lastName,
        },
      },
    });
  }

  return (
    <div className="flex gap-6">
      <div className="flex w-full items-center gap-2 text-nowrap">
        <span>Doctor First Name</span>
        <AutocompleteInput
          value={doctor?.["First-Name"]}
          required
          choices={firstNameChoices}
          onFocus={async () => {
            if (!doctor || doctor["First-Name"].length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChange={async (e) => {
            update("First-Name", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChoice={onDoctorChoice}
        />
      </div>

      <div className="flex w-full items-center gap-2 text-nowrap">
        <span>Doctor Last Name</span>
        <AutocompleteInput
          value={doctor?.["Last-Name"]}
          required
          choices={lastNameChoices}
          onFocus={async () => {
            if (!doctor || doctor["Last-Name"].length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChange={async (e) => {
            update("Last-Name", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChoice={onDoctorChoice}
        />
      </div>
    </div>
  );
}

function MedicineTargetInput() {
  const user = useAuthStore((state) => state.user);
  const { dispatch, medicine } = usePage();
  const [searchResults, setSearchResults] = useState<MedicineSearchResult>([]);
  const [resolvedForm, setResolvedForm] = useState<string | null>(null);

  const brandId = useId();
  const priorityId = useId();
  const genericId = useId();

  const genericChoices = useMemo(() => {
    if (medicine === null) {
      return [];
    }

    return searchResults.map((result) => ({
      label: `${result.genericName} (${result.drug})`,
      value: result.genericName,
    }));
  }, [searchResults, medicine]);

  const brandChoices = useMemo(() => {
    if (medicine === null) {
      return [];
    }

    return searchResults.map((result) => ({
      label: `${result.genericName} (${result.drug})`,
      value: result.brandName,
    }));
  }, [searchResults, medicine]);

  const formChoices = useMemo(() => {
    if (resolvedForm === null) {
      return [];
    }

    return [
      {
        label: resolvedForm,
        value: resolvedForm,
      },
    ];
  }, [resolvedForm]);

  function update<K extends keyof Medicine>(key: K, value: Medicine[K]) {
    if (medicine === null) {
      throw new Error(
        "Cannot update medicine when the first prescription is loading.",
      );
    }
    dispatch({
      type: "UPDATE_MEDICINE",
      medicine: MedicineSchema.parse({
        ...medicine,
        [key]: value,
      }),
    });
  }

  async function search(name: string, type: "generic" | "brand") {
    if (!user) {
      throw new Error("Cannot search medicines when not logged in.");
    }

    try {
      setSearchResults(
        await searchMedicines(user, name, {
          type,
          limit: 10,
        }),
      );
    } catch (e) {
      toast.error("Something went wrong while searching medicines.");
      throw e;
    }
  }

  async function resolveForm(form: string) {
    try {
      setResolvedForm(await resolveMedicineForm(form));
    } catch (e) {
      toast.error("Something went wrong while resolving form.");
      throw e;
    }
  }

  function onMedicineChoice(_: unknown, index: number) {
    if (medicine === null) {
      throw new Error(
        "Cannot select medicine when the first prescription is loading.",
      );
    }

    const result = searchResults[index];

    dispatch({
      type: "UPDATE_MEDICINE",
      medicine: {
        ...medicine,
        BrandName: result.brandName,
        GenericName: result.genericName,
        Strength: result.strength || medicine.Strength,
        Form: result.form || medicine.Form,
        Status: result.isActive ? "Active" : "In-Active",
      },
    });
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="grid grid-cols-[auto_1fr_auto_1fr] items-center gap-2">
        <span>Drug Name</span>
        <AutocompleteInput
          value={medicine?.GenericName}
          onChange={async (e) => {
            update("GenericName", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search(e.target.value, "generic");
          }}
          onFocus={async () => {
            if (!medicine || medicine.GenericName.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search(medicine.GenericName, "generic");
          }}
          choices={genericChoices}
          onChoice={onMedicineChoice}
        />
        <span className="ml-6">Rx Name</span>
        <AutocompleteInput
          className={cn(medicine?.SubstitutionAllowed && "opacity-50")}
          value={medicine?.BrandName}
          onChange={async (e) => {
            update("BrandName", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search(e.target.value, "brand");
          }}
          onFocus={async () => {
            if (!medicine || medicine.BrandName.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search(medicine.BrandName, "brand");
          }}
          choices={brandChoices}
          onChoice={onMedicineChoice}
        />
        <span className="text-nowrap">Select By</span>
        <div className="col-span-3 flex items-center gap-4">
          <RadioGroup
            className="flex gap-4 text-nowrap"
            value={medicine?.SelectBy ?? "Regular"}
            disabled={!medicine || !medicine.SubstitutionAllowed}
            onValueChange={(value) => {
              update("SelectBy", MedicineSelectionSchema.parse(value));
            }}
          >
            <div className="flex gap-2">
              <RadioGroupItem
                value="Generic (highest on-hand)"
                id={genericId}
              />
              <Label htmlFor={genericId}>Generic (highest on-hand)</Label>
            </div>
            <div className="flex gap-2">
              <RadioGroupItem value="Brand (highest cost)" id={brandId} />
              <Label htmlFor={brandId}>Brand (highest cost)</Label>
            </div>
            <div className="flex gap-2">
              <RadioGroupItem value="Priority Drug" id={priorityId} />
              <Label htmlFor={priorityId}>Priority Drug</Label>
            </div>
          </RadioGroup>
          <Button
            variant="secondary"
            disabled={!medicine || !medicine.SubstitutionAllowed}
            onClick={() => update("SelectBy", "Regular")}
          >
            <CircleX />
            Clear
          </Button>
        </div>

        <span>Strength</span>
        <Input
          value={medicine?.Strength}
          onChange={(e) => update("Strength", e.target.value)}
        />
        <span className="text-right">Form</span>
        <AutocompleteInput
          value={medicine?.Form}
          onChange={async (e) => {
            update("Form", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await resolveForm(e.target.value);
          }}
          onFocus={async (e) => {
            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await resolveForm(e.target.value);
          }}
          choices={formChoices}
          filter={() => true}
          onChoice={(choice) => update("Form", choice.value)}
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
      type: "UPDATE_MEDICINE",
      medicine: {
        ...medicine,
        [key]: value,
      },
    });
  }

  return (
    <div className="grid grid-cols-[auto_1fr_auto_1fr_auto_1fr] items-center gap-2">
      <span>Sig</span>
      <Input
        className="col-span-5"
        value={medicine?.["Sig-Instruction"]}
        onChange={(e) => update("Sig-Instruction", e.target.value)}
      />
      <span>Disp Qty</span>
      <Input
        type="number"
        min="0"
        value={medicine?.Quantity.toString()}
        onInput={(e) => {
          if (e.currentTarget.value.trim() === "") {
            e.currentTarget.value = "0";
          }
          update("Quantity", e.currentTarget.valueAsNumber || 0);
        }}
      />
      <div className="ml-3">
        <span className="mr-5 font-bold">+</span>
        <span>Refills</span>
      </div>
      <Input
        type="number"
        min="0"
        value={medicine?.Refills}
        onInput={(e) => {
          if (e.currentTarget.value.trim() === "") {
            e.currentTarget.value = "0";
          }
          update("Refills", e.currentTarget.valueAsNumber || 0);
        }}
      />
      <div className="ml-3 text-nowrap">
        <span className="mr-5 font-bold">=</span>
        <span>Auth Qty</span>
      </div>
      <Input value={authQuantity} readOnly />
      <span>Days Supply</span>
      <Input
        type="number"
        min="0"
        value={medicine?.Days}
        onInput={(e) => {
          if (e.currentTarget.value.trim() === "") {
            e.currentTarget.value = "0";
          }
          update("Days", e.currentTarget.valueAsNumber || 0);
        }}
      />
      <span className="text-right">Route</span>
      <Input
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
            <SelectValue />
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

      <div className="col-span-5 flex gap-2">
        <Input value={medicine?.Additional_Action} readOnly />
        <Checkbox
          disabled={state.showSkeleton}
          checked={!!medicine?.Special_Case}
          onClick={() => update("Special_Case", !medicine?.Special_Case)}
        >
          Special Case
        </Checkbox>
        <Checkbox
          disabled={state.showSkeleton}
          checked={!!medicine?.Disp_In_Pack_Size}
          onClick={() =>
            update("Disp_In_Pack_Size", !medicine?.Disp_In_Pack_Size)
          }
        >
          Pack Size
        </Checkbox>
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
        onClick={() => dispatch({ type: "PREV_MEDICINE" })}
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
        onClick={() => dispatch({ type: "NEXT_MEDICINE" })}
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
        <div>
          <div className="overflow-x-auto bg-green-300/40 p-4 dark:bg-green-700/40">
            <div className="mb-2 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="text-nowrap font-bold text-xl">
                  Rx #{medicine === null ? 0 : state.currentMedicineIndex + 1}{" "}
                  of{" "}
                  {prescription === null
                    ? 0
                    : prescription["Medicine-Details"].length}
                </div>
                {medicine === null || medicine.Status === "Not-Found" ? (
                  <Badge className="bg-red-300 text-foreground dark:bg-red-800">
                    <X />
                    Not Found
                  </Badge>
                ) : medicine.Status === "In-Active" ? (
                  <Badge className="bg-green-300 text-foreground dark:bg-green-700">
                    <Check />
                    Active
                  </Badge>
                ) : (
                  <Badge className="bg-yellow-300 text-foreground dark:bg-yellow-800">
                    <Slash />
                    Inactive
                  </Badge>
                )}
              </div>

              <div className="col-span-4 flex items-center gap-2">
                <Checkbox
                  disabled={!medicine}
                  checked={!!medicine?.SubstitutionAllowed}
                  onCheckedChange={(value) => {
                    if (medicine === null) {
                      throw new Error("Cannot update medicine when loading.");
                    }

                    dispatch({
                      type: "UPDATE_MEDICINE",
                      medicine: {
                        ...medicine,
                        SelectBy: value ? medicine.SelectBy : "Regular",
                        SubstitutionAllowed: !!value,
                      },
                    });
                  }}
                >
                  Substitutions Allowed
                </Checkbox>
              </div>

              <div>
                <div className="flex items-center gap-2 font-bold text-xl">
                  <Button
                    variant="secondary"
                    disabled={state.showSkeleton}
                    onClick={() =>
                      dispatch({
                        type: "CREATE_MEDICINE",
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
                        Select Medicine to Delete
                      </DropdownMenuLabel>
                      <DropdownMenuSeparator />
                      {prescription === null
                        ? undefined
                        : prescription["Medicine-Details"].map((m, i) => (
                            <DropdownMenuItem
                              variant="destructive"
                              key={`${m.Name}-${i}`}
                              onClick={() =>
                                dispatch({ type: "DELETE_MEDICINE", index: i })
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
            onClick={() => dispatch({ type: "CREATE_MEDICINE" })}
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
  notReviewed: EyeOff,
  reviewed: Eye,
  success: Check,
  failed: X,
};

function PrescriptionNavigator() {
  const { state, dispatch, prescription } = usePage();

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

function areRequiredFieldsFilled(prescription: Prescription) {
  return (
    !!prescription["Patient-Details"]["First-Name"] &&
    !!prescription["Patient-Details"]["Last-Name"] &&
    !!prescription["Doctor-Details"]["First-Name"] &&
    !!prescription["Doctor-Details"]["Last-Name"]
  );
}

function AdjudicationDecisionController() {
  const { oldAdjudication, defaultValues } = useSettingsStore();
  const { state, dispatch } = usePage();

  const fillLaterId = useId();
  const fillNowId = useId();

  if (!oldAdjudication) {
    return null;
  }

  return (
    <RadioGroup
      disabled={state.showSkeleton}
      className="flex gap-8"
      value={state.adjudicationDecision ?? defaultValues.adjudicationDecision}
      onValueChange={(value) => {
        dispatch({
          type: "SET_ADJUDICATION_DECISION",
          value: AdjudicationDecisionSchema.parse(value),
        });
      }}
    >
      <div className="flex items-center gap-2">
        <RadioGroupItem value="Fill Later" id={fillLaterId} />
        <Label className="text-nowrap" htmlFor={fillLaterId}>
          Fill Later
        </Label>
      </div>
      <div className="flex items-center gap-2">
        <RadioGroupItem value="Fill Now" id={fillNowId} />
        <Label className="text-nowrap" htmlFor={fillNowId}>
          Fill Now
        </Label>
      </div>
    </RadioGroup>
  );
}

function SubmitController() {
  const { workName } = Route.useParams();
  const { state, dispatch, prescription, save } = usePage();
  const { dispatch: overlayDispatch } = usePendingOverlay();

  const defaultValues = useSettingsStore((state) => state.defaultValues);

  const [continueOnFailure, setContinueOnFailure] = useState(
    defaultValues.continueOnFailure,
  );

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
        if (p["Medicine-Details"].slice(1).some((m) => !m.isReviewed)) {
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

  const reviewedDisableReason = useMemo(() => {
    const reviewedPrescriptions = state.prescriptions
      .map((p, i) => ({ ...p, i }))
      .filter((p) => p.status === "reviewed");

    if (reviewedPrescriptions.length === 0) {
      return "All reviewed prescriptions have been submitted.";
    }

    for (const p of reviewedPrescriptions) {
      if (disabledReasons[p.i] !== null) {
        return disabledReasons[p.i];
      }
    }
    return null;
  }, [state.prescriptions, disabledReasons]);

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
      type: "SET_SHOW_PENDING_OVERLAY",
      value: true,
    });

    dispatch({ type: "NAVIGATE", index });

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
        type: "SET_SHOW_PENDING_OVERLAY",
        value: false,
      });
      error(`Saving prescription failed: ${e}`);
      throw e;
    }

    const extracted = getExtraction(p);
    let agentReturnCode = 0;

    try {
      await upload(p);
    } catch (e) {
      dispatch({
        type: "UPDATE",
        prescription: { ...p, status: "failed", agentError: `${e}` },
      });

      if (e instanceof AgentError) {
        toast.error(e.message);
        agentReturnCode = e.returnCode;
        return;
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
        type: "SET_SHOW_PENDING_OVERLAY",
        value: false,
      });

      sendTelemetry(workName, p.name, await extracted, p, agentReturnCode);
    }
    dispatch({
      type: "UPDATE",
      prescription: { ...p, status: "success", agentError: null },
    });
    toast.success(
      `Successfully submitted prescription '${state.prescriptions[index].title}'.`,
    );
  }

  return (
    <div className="flex flex-shrink-0">
      <div className="flex items-center gap-2">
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
              type: "UPDATE",
              prescription: {
                ...prescription,
                startOver: !!value,
              },
            });
          }}
        >
          Start Over
        </Checkbox>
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
          <Checkbox
            disabled={state.showSkeleton}
            checked={continueOnFailure}
            onCheckedChange={(value) => setContinueOnFailure(!!value)}
          >
            Continue On Failure
          </Checkbox>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                disabled={state.showSkeleton || state.isAddingPrescriptions}
              >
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
                      disabled={!!reviewedDisableReason}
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
                      Reviewed
                    </DropdownMenuItem>
                  </span>
                </TooltipTrigger>
                {reviewedDisableReason && (
                  <TooltipContent>{reviewedDisableReason}</TooltipContent>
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
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const { workName } = Route.useParams();
  const { state, prescription, dispatch } = usePage();

  return (
    <div className="flex justify-between gap-2 overflow-x-auto">
      <div className="flex gap-2">
        <Popover>
          <PopoverTrigger asChild>
            <Button disabled={state.showSkeleton} variant="secondary">
              <Plus />
              Add Prescriptions
              <ChevronDown />
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-full">
            <PrescriptionAdder
              onFiles={async (files) => {
                if (!user) {
                  throw new Error(
                    "Cannot add prescriptions when the user is not logged in.",
                  );
                }

                dispatch({ type: "SET_IS_ADDING_PRESCRIPTIONS", value: true });

                try {
                  for (const file of files) {
                    const prescription = await extractPrescription(
                      file,
                      workName,
                      user,
                    );

                    dispatch({ type: "ADD", prescription });
                  }
                } catch (e) {
                  if (e instanceof UnauthorizedError) {
                    await logout();
                    return;
                  }
                } finally {
                  dispatch({
                    type: "SET_IS_ADDING_PRESCRIPTIONS",
                    value: false,
                  });
                }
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
                if (!user) {
                  throw new Error(
                    "Cannot extract again when the user is not logged in.",
                  );
                }

                if (prescription === null) {
                  throw new Error(
                    "Cannot extract again while the first prescription is loading.",
                  );
                }

                const toastId = toast.loading(
                  `Extracting prescription '${prescription.name}' again...`,
                );

                dispatch({
                  type: "SET_SHOW_SKELETON",
                  value: true,
                });

                try {
                  const bytes = await readBytes(
                    state.prescriptions[state.currentIndex]["Image-Path"],
                  );
                  const newPrescription = await extractPrescription(
                    new File([bytes], prescription.name),
                    workName,
                    user,
                    { reExtract: true },
                  );

                  dispatch({
                    type: "UPDATE",
                    prescription: { ...newPrescription, status: "reviewed" },
                  });

                  toast.dismiss(toastId);
                } catch (e) {
                  if (e instanceof UnauthorizedError) {
                    await logout();
                    return;
                  }

                  toast.error(
                    `Something went wrong while extracting prescription '${prescription.name}' again. Please try again.`,
                    {
                      id: toastId,
                    },
                  );
                  throw e;
                } finally {
                  dispatch({
                    type: "SET_SHOW_SKELETON",
                    value: false,
                  });
                }
              }}
            >
              <RotateCcw className="text-inherit" />
              {prescription?.title}
            </DropdownMenuItem>
            {state.prescriptions.length > 1 && (
              <DropdownMenuItem
                onClick={async () => {
                  if (!user) {
                    throw new Error(
                      "Cannot extract again when the user is not logged in.",
                    );
                  }

                  const toastId = toast.loading(
                    "Extracting all prescriptions again...",
                  );

                  const prescriptions = [...state.prescriptions];

                  dispatch({
                    type: "RESET",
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
                          user,
                          { reExtract: true },
                        )),
                        status: i === 0 ? "reviewed" : "notReviewed",
                      };
                    } catch (e) {
                      if (e instanceof UnauthorizedError) {
                        await logout();
                        return;
                      }

                      error(`Failed to extract all prescriptions again: ${e}`);
                      console.error(e);
                      toast.error(`
                        Something went wrong while extracting prescription '${p.name}' again. Please try again.`);
                      newPrescription = p;
                    }

                    dispatch({
                      type: "ADD",
                      prescription: newPrescription,
                    });

                    if (i === 0) {
                      dispatch({
                        type: "SET_SHOW_SKELETON",
                        value: false,
                      });
                    }
                    i++;
                  }

                  dispatch({
                    type: "SET_IS_ADDING_PRESCRIPTIONS",
                    value: false,
                  });

                  toast.dismiss(toastId);
                }}
              >
                <RotateCcw className="text-inherit" />
                All
              </DropdownMenuItem>
            )}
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
                dispatch({ type: "DELETE" });
              }}
            >
              <Trash2 />
              {prescription?.title}
            </DropdownMenuItem>
            {state.prescriptions.length > 1 && (
              <DropdownMenuItem
                variant="destructive"
                onClick={async () => {
                  await clearWork(workName);

                  dispatch({ type: "DELETE_ALL" });
                }}
              >
                <Trash2 />
                All
              </DropdownMenuItem>
            )}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <AdjudicationDecisionController />

      <SubmitController />
    </div>
  );
}

function WorkSpace() {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const { workName } = Route.useParams();
  const { scan: doScan } = Route.useSearch();
  const setPrescriptionName = usePrescriptionStore(
    (state) => state.setPrescriptionName,
  );

  const { state, prescription, dispatch, load, save, scan } = usePage();
  const prescriptionsRef = useRef<Prescription[]>(state.prescriptions);
  const [isSaveDialogOpen, setIsSaveDialogOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (prescription === null) {
      return;
    }

    setPrescriptionName(prescription.name);
  }, [prescription, setPrescriptionName]);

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
  // biome-ignore lint/correctness/useExhaustiveDependencies: only run at initial render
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
  }, []);

  const isMounted = useRef(false);

  // biome-ignore lint/correctness/useExhaustiveDependencies: only run at initial render
  useEffect(() => {
    (async () => {
      if (isMounted.current) {
        return;
      }
      isMounted.current = true;

      try {
        await load();
      } catch (e) {
        error(`Failed to load prescriptions: ${e}`);
        console.error(e);
        toast.error("Something went wrong while loading prescriptions.");

        return;
      }

      if (!doScan) {
        return;
      }

      await scan();
    })();

    return () => {
      dispatch({ type: "RESET" });
    };
  }, []);

  return (
    <div className="flex h-full w-full flex-col transition-colors duration-300">
      <AlertDialog open={isSaveDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Save Changes?</AlertDialogTitle>
            <AlertDialogDescription asChild>
              {isSaving ? (
                "Saving..."
              ) : (
                <p>
                  "Do you want to save your changes before closing the
                  application? Any unsaved changes will be lost."
                </p>
              )}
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
                  const promises = [];
                  for (const prescription of prescriptionsRef.current) {
                    promises.push(save(prescription));
                  }
                  try {
                    await Promise.all(promises);
                  } catch (e) {
                    error(
                      `Failed to save prescriptions while closing the application: ${e}`,
                    );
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
      {!state.isAddingPrescriptions &&
      !state.isScanningPrescriptions &&
      !state.isLoadingPrescriptions &&
      state.prescriptions.length === 0 ? (
        <PrescriptionAdder
          onFiles={async (files) => {
            if (!user) {
              throw new Error("Cannot add prescriptions when not logged in.");
            }
            dispatch({ type: "SET_SHOW_SKELETON", value: true });
            dispatch({ type: "SET_IS_ADDING_PRESCRIPTIONS", value: true });
            let i = 0;
            try {
              for (const file of files) {
                const prescription = await extractPrescription(
                  file,
                  workName,
                  user,
                );
                dispatch({
                  type: "ADD",
                  prescription: {
                    ...prescription,
                    status: i === 0 ? "reviewed" : "notReviewed",
                  },
                });

                if (i === 0) {
                  dispatch({ type: "SET_SHOW_SKELETON", value: false });
                }
                i++;
              }
            } catch (e) {
              if (e instanceof UnauthorizedError) {
                await logout();
                return;
              }
              toast.error(
                "Something went wrong while extracting prescriptions. Please try again later.",
              );
              console.error(e);
            } finally {
              dispatch({ type: "SET_SHOW_SKELETON", value: false });
              dispatch({ type: "SET_IS_ADDING_PRESCRIPTIONS", value: false });
            }
          }}
        />
      ) : (
        <div className="flex flex-1 flex-col gap-4">
          <ResizablePanelGroup
            className="min-h-0 flex-1"
            direction="horizontal"
          >
            <ResizablePanel className="mr-2 flex flex-col gap-4 overflow-x-auto rounded">
              <div className="flex-shrink-0">
                <PrescriptionNavigator />
              </div>
              <div className="min-h-0 flex-1">
                {prescription && <PdfViewer />}
              </div>
            </ResizablePanel>
            <ResizableHandle />
            <ResizablePanel className="ml-2 flex flex-col gap-2">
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
