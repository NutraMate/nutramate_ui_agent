import { createFileRoute } from "@tanstack/react-router";
import PrescriptionDropZone from "@/components/prescription-drop-zone";
import { ACCEPTED_PRESCRIPTION_IMAGE_FORMATS } from "@/utils/constants";
import {
  extractPrescription,
  loadPrescriptions,
  type Prescription,
  savePrescription,
} from "@/api/storage";
import { toast } from "sonner";
import { error, warn } from "@tauri-apps/plugin-log";
import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useReducer,
} from "react";

export const Route = createFileRoute("/(authenticated)/workspace/$workName")({
  component: Page,
});

type State = {
  prescriptions: Prescription[];
  currentIndex: number;
  currentMedicineIndex: number;
  isLoading: boolean;
};

type Action =
  | { type: "add"; prescriptions: Prescription[] }
  | { type: "update"; prescription: Prescription }
  | { type: "remove" }
  | { type: "clear" }
  | { type: "save" }
  | { type: "prev" }
  | { type: "next" }
  | { type: "prevMedicine" }
  | { type: "nextMedicine" }
  | { type: "navigate"; index: number }
  | { type: "setIsLoading"; value: boolean };

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "add":
      return {
        ...state,
        prescriptions: [...state.prescriptions, ...action.prescriptions],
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
    case "remove":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
      };
    case "clear":
      return { ...state, prescriptions: [] };
    case "prev": {
      if (state.currentIndex === 0) {
        warn("Cannot navigate before the first prescription");
        return state;
      }
      const prevIndex = state.currentIndex - 1;
      const prevPrescription = {
        ...state.prescriptions[prevIndex],
        isSeen: true,
      };
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, prevIndex),
          prevPrescription,
          ...state.prescriptions.slice(prevIndex + 1),
        ],
        currentIndex: prevIndex,
      };
    }
    case "next": {
      if (state.currentIndex === state.prescriptions.length - 1) {
        warn("Cannot navigate past the last prescription");
        return state;
      }
      const nextIndex = state.currentIndex + 1;
      const nextPrescription = {
        ...state.prescriptions[nextIndex],
        isSeen: true,
      };
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, nextIndex),
          nextPrescription,
          ...state.prescriptions.slice(nextIndex + 1),
        ],
        currentIndex: nextIndex,
      };
    }
    case "prevMedicine": {
      if (state.currentMedicineIndex === 0) {
        warn("Cannot navigate before the first medicine");
        return state;
      }
      const currentPrescription = state.prescriptions[state.currentIndex];
      const nextIndex = state.currentMedicineIndex - 1;
      const nextMedicine = {
        ...currentPrescription["Medicine-Details"][nextIndex],
        isSeen: true,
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
      const nextMedicine = {
        ...currentPrescription["Medicine-Details"][nextIndex],
        isSeen: true,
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
            isSeen: true,
          },
          ...state.prescriptions.slice(action.index + 1),
        ],
        currentIndex: action.index,
      };
    case "setIsLoading":
      return { ...state, isLoading: action.value };
  }
  return state;
}

const PageContext = createContext<{
  state: State;
  dispatch: React.Dispatch<Action>;
} | null>(null);

function PageProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(reducer, {
    prescriptions: [],
    currentIndex: 0,
    currentMedicineIndex: 0,
    isLoading: true,
  });
  return (
    <PageContext.Provider value={{ state, dispatch }}>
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

function Page() {
  return (
    <PageProvider>
      <WorkSpace />
    </PageProvider>
  );
}

function WorkSpace() {
  const { workName } = Route.useParams();
  const { state, dispatch } = usePage();
  const json = useMemo(() => JSON.stringify(state, null, 2), [state]);

  useEffect(() => {
    dispatch({ type: "setIsLoading", value: true });

    (async () => {
      for await (const prescription of loadPrescriptions(workName)) {
        dispatch({ type: "add", prescriptions: [prescription] });
      }
      dispatch({ type: "setIsLoading", value: false });
    })();
  }, [workName, dispatch]);

  return (
    <div className="h-full w-full">
      {!state.isLoading && state.prescriptions.length === 0 ? (
        <PrescriptionDropZone
          accept={ACCEPTED_PRESCRIPTION_IMAGE_FORMATS}
          onDrop={async (files) => {
            for (const file of files) {
              const prescription = await extractPrescription(file, workName);
              dispatch({ type: "add", prescriptions: [prescription] });
              await savePrescription(prescription);
            }

            toast.success(
              `Successfully extracted ${files.length} prescription${
                files.length === 1 ? "" : "s"
              }.`,
            );
          }}
        />
      ) : (
        <div>{json}</div>
      )}
    </div>
  );
}
