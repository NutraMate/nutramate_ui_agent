import { createFileRoute } from "@tanstack/react-router";
import PrescriptionDropZone from "@/components/prescription-drop-zone";
import { ACCEPTED_PRESCRIPTION_IMAGE_FORMATS } from "@/utils/constants";
import {
  Doctor,
  extractPrescription,
  loadPrescriptions,
  Patient,
  type Prescription,
  savePrescription,
} from "@/api/storage";
import { toast } from "sonner";
import { error, warn } from "@tauri-apps/plugin-log";
import { convertFileSrc } from "@tauri-apps/api/core";
import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useReducer,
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
import { readBytes } from "@/api/file-system";
import { Loader2 } from "lucide-react";
import ErrorInput from "@/components/error-input";
import { Skeleton } from "@/components/ui/skeleton";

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

const initialState: State = {
  prescriptions: [],
  currentIndex: 0,
  currentMedicineIndex: 0,
  isLoading: false,
};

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
      return { ...initialState };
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
  const [state, dispatch] = useReducer(reducer, initialState);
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

function PrescriptionNavigator() {
  const { state, dispatch } = usePage();

  return (
    <div className="flex gap-2">
      <Button
        variant={"secondary"}
        disabled={state.currentIndex === 0}
        onClick={() => dispatch({ type: "prev" })}
      >
        Prev
      </Button>
      <Select
        value={state.currentIndex.toString()}
        onValueChange={(value) =>
          dispatch({ type: "navigate", index: parseInt(value) })
        }
      >
        <SelectTrigger className="!bg-background w-full">
          <SelectValue placeholder="Select a Prescription" />
        </SelectTrigger>
        <SelectContent>
          {state.prescriptions.map((prescription, index) => (
            <SelectItem
              key={`${prescription.title}-${index}`}
              value={index.toString()}
            >
              {prescription.title}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <Button
        disabled={state.currentIndex === state.prescriptions.length - 1}
        onClick={() => dispatch({ type: "next" })}
      >
        Next
      </Button>
    </div>
  );
}

function PdfViewer() {
  const { state } = usePage();

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only update when current index changes
  const src = useMemo(
    () =>
      state.prescriptions.length === 0
        ? undefined
        : `${convertFileSrc(
            state.prescriptions[state.currentIndex]["Image-Path"],
          )}#view=FitH`,
    [state.currentIndex, state.prescriptions.length],
  );

  return (
    <iframe
      title="Prescription Viewer"
      src={src}
      className="h-full w-full rounded"
    />
  );
}

function PatientInput() {
  const { state, dispatch } = usePage();
  const patient = state.prescriptions[state.currentIndex]?.["Patient-Details"];

  function update(patient: Patient) {
    dispatch({
      type: "update",
      prescription: {
        ...state.prescriptions[state.currentIndex],
        "Patient-Details": patient,
      },
    });
  }

  return (
    <div className="flex gap-15">
      {state.prescriptions.length === 0 ? (
        Array.from({ length: 3 }).map((_, index) => (
          <Skeleton
            // biome-ignore lint/suspicious/noArrayIndexKey: It's okay because it's static
            key={index}
            className="mb-4 h-10 w-1/3"
          />
        ))
      ) : (
        <>
          <div className="flex h-full w-full basis-2/5 items-center gap-4">
            <span className="-translate-y-2 text-nowrap">
              Patient First Name
            </span>
            <ErrorInput
              className="!bg-background"
              placeholder="Patient First Name"
              value={patient["First-Name"]}
              required
              preserveErrorSpace
              onChange={(e) => {
                update({ ...patient, "First-Name": e.target.value });
              }}
            />
          </div>
          <div className="flex h-full w-full basis-2/5 items-center gap-4">
            <span className="-translate-y-2 text-nowrap">
              Patient Last Name
            </span>
            <ErrorInput
              className="!bg-background"
              placeholder="Patient Last Name"
              value={patient["Last-Name"]}
              required
              preserveErrorSpace
              onChange={(e) => {
                update({ ...patient, "Last-Name": e.target.value });
              }}
            />
          </div>

          <div className="flex h-full w-full basis-1/5 items-center gap-4">
            <span className="-translate-y-2 text-nowrap">PHN</span>
            <ErrorInput
              className="!bg-background"
              placeholder="PHN"
              value={patient.PHN}
              required
              preserveErrorSpace
              onChange={(e) => {
                update({ ...patient, PHN: e.target.value });
              }}
            />
          </div>
        </>
      )}
    </div>
  );
}

function DoctorInput() {
  const { state, dispatch } = usePage();
  const doctor = state.prescriptions[state.currentIndex]?.["Doctor-Details"];

  function update(doctor: Doctor) {
    dispatch({
      type: "update",
      prescription: {
        ...state.prescriptions[state.currentIndex],
        "Doctor-Details": doctor,
      },
    });
  }

  return (
    <div className="flex gap-15">
      {state.prescriptions.length === 0 ? (
        Array.from({ length: 3 }).map((_, index) => (
          <Skeleton
            // biome-ignore lint/suspicious/noArrayIndexKey: It's okay because it's static
            key={index}
            className="mb-4 h-10 w-1/3"
          />
        ))
      ) : (
        <>
          <div className="flex h-full w-full items-center gap-4">
            <span className="-translate-y-2 text-nowrap">
              Doctor First Name
            </span>
            <ErrorInput
              className="!bg-background"
              placeholder="Doctor First Name"
              value={doctor["First-Name"]}
              required
              preserveErrorSpace
              onChange={(e) => {
                update({ ...doctor, "First-Name": e.target.value });
              }}
            />
          </div>
          <div className="flex h-full w-full items-center gap-4">
            <span className="-translate-y-2 text-nowrap">Doctor Last Name</span>
            <ErrorInput
              className="!bg-background"
              placeholder="Doctor Last Name"
              value={doctor["Last-Name"]}
              required
              preserveErrorSpace
              onChange={(e) => {
                update({ ...doctor, "Last-Name": e.target.value });
              }}
            />
          </div>
        </>
      )}
    </div>
  );
}

function WorkSpace() {
  const { workName } = Route.useParams();
  const { state, dispatch } = usePage();
  const json = useMemo(
    () => JSON.stringify(state.prescriptions[state.currentIndex], null, 2),
    [state],
  );

  useEffect(() => {
    let isCancelled = false;
    dispatch({ type: "setIsLoading", value: true });

    (async () => {
      for await (const prescription of loadPrescriptions(workName)) {
        if (isCancelled) break;
        dispatch({ type: "add", prescriptions: [prescription] });
      }
      dispatch({ type: "setIsLoading", value: false });
    })();

    return () => {
      isCancelled = true;
      dispatch({ type: "clear" });
    };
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
        <>
          <div className="flex flex-col gap-4 rounded bg-sky-300/30 p-4 dark:bg-sky-700/30">
            <PrescriptionNavigator />
            <PdfViewer />
          </div>
          <div className="w-1/2 rounded bg-yellow-300/30 p-4 pb-0 dark:bg-yellow-700/30">
            <PatientInput />
          </div>
          <div className="w-1/2 rounded bg-pink-300/30 p-4 pb-0 dark:bg-pink-700/30">
            <DoctorInput />
          </div>
          {json}
        </>
      )}
    </div>
  );
}
