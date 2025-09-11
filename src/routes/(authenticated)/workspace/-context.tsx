import {
  NotAvailableError,
  RateLimitError,
  UnauthorizedError,
} from "@/api/errors";
import {
  type AdjudicationDecision,
  AdjudicationDecisionSchema,
  extractPrescriptionAndSave,
  loadPrescriptions,
  type Medicine,
  MedicineSchema,
  type Prescription,
  savePrescription,
} from "@/api/storage";
import { useSettingsStore } from "@/stores/settings";
import { error, info, warn } from "@tauri-apps/plugin-log";
import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useMemo,
  useReducer,
  type Dispatch,
} from "react";
import { toast } from "sonner";
import Dynamsoft from "dwt";
import { useAuthStore } from "@/stores/auth";
import { ScannerErrorSchema, useScanner } from "@/hooks/use-scanner";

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
  | { type: "NAVIGATE_MEDICINE"; index: number }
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
    case "NAVIGATE_MEDICINE":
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
            "Medicine-Details": state.prescriptions[action.index][
              "Medicine-Details"
            ].map((medicine: Medicine, index: number) =>
              index === action.index
                ? {
                    ...medicine,
                    isReviewed: true,
                  }
                : medicine,
            ),
          },
          ...state.prescriptions.slice(action.index + 1),
        ],
        currentMedicineIndex: action.index,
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

export const WorkspaceContext = createContext<{
  state: State;
  prescription: Prescription | null;
  medicine: Medicine | null;
  dispatch: Dispatch<Action>;
  load: () => Promise<void>;
  save: (prescription: Prescription) => Promise<void>;
  scan: () => Promise<void>;
} | null>(null);

interface WorkspaceProviderProps {
  workName: string;
  children: ReactNode;
}

export function WorkspaceProvider({
  workName,
  children,
}: WorkspaceProviderProps) {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const defaultValues = useSettingsStore((state) => state.defaultValues);

  const [state, dispatch] = useReducer(reducer, initialState);
  const { scanner } = useScanner();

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

      throw e;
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
        throw e;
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

    if (state.prescriptions.length === 0) {
      dispatch({ type: "SET_SHOW_SKELETON", value: true });
    }
    dispatch({ type: "SET_IS_SCANNING_PRESCRIPTIONS", value: true });

    let numImages = 0;
    let promise = (async () => {
      scanner.RemoveAllImages();

      await scanner.AcquireImageAsync({
        IfShowUI: false,
        IfDuplexEnabled: false,
      });

      numImages = scanner.HowManyImagesInBuffer;
      info(`Number of scanned images: ${numImages}`);
    })();

    toast.promise(promise, {
      loading: "Scanning prescriptions...",
    });

    try {
      await promise;
    } catch (e) {
      try {
        const err = ScannerErrorSchema.parse(e);
        switch (err.code) {
          case -1020:
            toast.error(
              "Paper jam detected in the selected scanner. Please clear the jam and try again",
            );
            break;
          case -1023:
            toast.error("The selected scanner is offline. Is it turned on?");
            break;
          default:
            toast.error(err.message);
            break;
        }
      } catch (e) {
        toast.error(`Something went wrong while scanning prescriptions`);
        throw e;
      } finally {
        dispatch({ type: "SET_SHOW_SKELETON", value: false });
        dispatch({ type: "SET_IS_SCANNING_PRESCRIPTIONS", value: false });
      }

      throw e;
    }

    if (numImages === 0) {
      toast.warning(
        "There were no papers in the scanner's automatic document feeder.",
      );
      return;
    }

    const errors: Error[] = [];
    let shouldLogout = false;

    promise = (async () => {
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

        const fileName = `scanned-${i}.jpg`;

        const imageFile = new File([imageBlob], fileName, {
          type: imageBlob.type,
        });
        const [prescription, e] = await extractPrescriptionAndSave(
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

        if (i === 0) {
          dispatch({ type: "SET_SHOW_SKELETON", value: false });
        }

        if (e === null) {
          continue;
        }

        if (e instanceof UnauthorizedError) {
          shouldLogout = true;
        } else if (e instanceof NotAvailableError) {
          toast.error(
            "Our server is currently not available. Please try again later.",
          );
        } else if (e instanceof RateLimitError) {
          toast.error(
            "You have reached the maximum number of prescriptions per day. Please try again tomorrow.",
          );
        } else {
          toast.error(
            `Something went wrong while extracting prescription '${fileName}'. Please try again later.`,
          );
          errors.push(e);
        }
      }
    })();

    toast.promise(promise, {
      loading: "Extracting prescriptions...",
    });

    try {
      await promise;
    } finally {
      scanner.RemoveAllImages();
      dispatch({ type: "SET_SHOW_SKELETON", value: false });
      dispatch({
        type: "SET_IS_SCANNING_PRESCRIPTIONS",
        value: false,
      });
    }

    if (shouldLogout) {
      logout();
    }

    if (errors.length > 0) {
      throw new AggregateError(
        errors,
        "Failed to extract scanned prescriptions.",
      );
    }
  }, [user, scanner, workName, state.prescriptions.length, logout]);

  return (
    <WorkspaceContext.Provider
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
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  const context = useContext(WorkspaceContext);
  if (context === null) {
    throw new Error("useWorkspace must be used inside WorkspaceProvider");
  }
  return context;
}
