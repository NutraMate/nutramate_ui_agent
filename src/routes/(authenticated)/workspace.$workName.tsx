import { createFileRoute } from "@tanstack/react-router";
import PrescriptionDropZone from "@/components/prescription-drop-zone";
import { ACCEPTED_PRESCRIPTION_IMAGE_FORMATS } from "@/utils/constants";
import {
  type Doctor,
  extractPrescription,
  loadPrescriptions,
  type Medicine,
  type MedicineNameType,
  MedicineSchema,
  type MedicineStatus,
  MedicineStatusSchema,
  type Patient,
  type Prescription,
  savePrescription,
} from "@/api/storage";
import { toast } from "sonner";
import { error, warn } from "@tauri-apps/plugin-log";
import { convertFileSrc } from "@tauri-apps/api/core";
import {
  type ComponentProps,
  createContext,
  useContext,
  useEffect,
  useMemo,
  useReducer,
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
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Pill,
  Plus,
  Stethoscope,
  Trash2,
  UserRound,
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
  | { type: "addMedicine"; medicine: Medicine }
  | { type: "update"; prescription: Prescription }
  | { type: "updateMedicine"; medicine: Medicine }
  | { type: "delete" }
  | { type: "deleteMedicine"; index: number }
  | { type: "clear" }
  | { type: "save" }
  | { type: "prev" }
  | { type: "prevMedicine" }
  | { type: "next" }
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
    case "addMedicine":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          {
            ...state.prescriptions[state.currentIndex],
            "Medicine-Details": [
              ...state.prescriptions[state.currentIndex]["Medicine-Details"],
              action.medicine,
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
    case "delete":
      return {
        ...state,
        prescriptions: [
          ...state.prescriptions.slice(0, state.currentIndex),
          ...state.prescriptions.slice(state.currentIndex + 1),
        ],
        currentIndex: Math.min(
          state.prescriptions.length - 1,
          state.currentIndex,
        ),
      };
    case "deleteMedicine": {
      const newMedicines = [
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
        currentMedicineIndex: Math.min(
          newMedicines.length - 1,
          state.currentMedicineIndex < action.index
            ? state.currentMedicineIndex
            : state.currentMedicineIndex - 1,
        ),
      };
    }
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
  prescription: Prescription;
  medicines: Medicine[];
  dispatch: React.Dispatch<Action>;
  isPending: boolean;
} | null>(null);

function PageProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  const isPending = useMemo(
    () => state.isLoading && state.prescriptions.length === 0,
    [state.isLoading, state.prescriptions.length],
  );
  return (
    <PageContext.Provider
      value={{
        state,
        dispatch,
        isPending,
        prescription: state.prescriptions[state.currentIndex],
        medicines:
          state.prescriptions[state.currentIndex]?.["Medicine-Details"],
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
  return <BaseSkeleton className="mb-4 h-10 w-full" />;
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
  const { isPending } = usePage();

  return (
    <div className={cn("flex h-full w-full items-center gap-4", className)}>
      {label && <span className="text-nowrap">{label}</span>}
      {isPending ? (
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

function PrescriptionNavigator() {
  const { state, dispatch } = usePage();

  return (
    <div className="flex gap-2 overflow-x-auto overflow-y-hidden">
      <Button
        variant={"secondary"}
        disabled={state.currentIndex === 0}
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
        <ChevronRight />
      </Button>
    </div>
  );
}

function PdfViewer() {
  const { state, isPending } = usePage();

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only update when current index changes
  const src = useMemo(
    () =>
      isPending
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
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <UserRound />
        <h3 className="font-semibold text-lg">Patient</h3>
      </div>
      <div className="flex gap-15">
        <Input
          className="basis-2/5"
          label="First Name"
          value={patient?.["First-Name"]}
          required
          onChange={(e) => {
            update({ ...patient, "First-Name": e.target.value });
          }}
        />
        <Input
          className="basis-2/5"
          label="Last Name"
          value={patient?.["Last-Name"]}
          required
          onChange={(e) => {
            update({ ...patient, "Last-Name": e.target.value });
          }}
        />
        <Input
          className="basis-1/5"
          label="PHN"
          value={patient?.PHN}
          required
          onChange={(e) => {
            update({ ...patient, PHN: e.target.value });
          }}
        />
      </div>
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
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <Stethoscope />
        <h3 className="font-semibold text-lg">Doctor</h3>
      </div>
      <div className="flex gap-15">
        <Input
          label={"First Name"}
          value={doctor?.["First-Name"]}
          required
          onChange={(e) => {
            update({ ...doctor, "First-Name": e.target.value });
          }}
        />
        <Input
          label={"Last Name"}
          value={doctor?.["Last-Name"]}
          required
          onChange={(e) => {
            update({ ...doctor, "Last-Name": e.target.value });
          }}
        />
      </div>
    </div>
  );
}

function MedicineTargetInput() {
  const { state, dispatch, isPending } = usePage();
  const medicines =
    state.prescriptions[state.currentIndex]?.["Medicine-Details"];

  function updateNameType(nameType: MedicineNameType) {
    dispatch({
      type: "updateMedicine",
      medicine: {
        ...medicines[state.currentMedicineIndex],
        nameType,
      },
    });
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between gap-10">
        <div className="flex items-center gap-2">
          <Pill />
          <span className="text-nowrap font-bold text-xl">
            Rx #{isPending ? 0 : state.currentMedicineIndex + 1}
          </span>
        </div>

        <div>
          <div className="flex items-center gap-2 font-bold text-xl">
            <span className="text-nowrap">Total Rx:</span>
            <Input
              className="size-9"
              inputClassName="min-w-none"
              readOnly
              value={isPending ? 0 : medicines.length}
            />
            <Button
              variant="secondary"
              onClick={() =>
                dispatch({
                  type: "addMedicine",
                  medicine: MedicineSchema.parse({
                    BrandName: "New Rx",
                  }),
                })
              }
            >
              <Plus />
              Add
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="secondary">
                  <Trash2 />
                  Delete
                  <ChevronDown />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuLabel>Select medicine to delete</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {medicines === undefined
                  ? undefined
                  : medicines.map((m, i) => (
                      <DropdownMenuItem
                        className="cursor-pointer text-destructive"
                        key={`${m.Name}-${i}`}
                        onClick={() =>
                          dispatch({ type: "deleteMedicine", index: i })
                        }
                      >
                        <Trash2 className="text-inherit" />
                        {`Rx #${i + 1} - ${m.Name}`}
                      </DropdownMenuItem>
                    ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-[auto_1fr_auto_1fr] items-center gap-2">
        <Toggle
          onClick={() => updateNameType("Brand Name")}
          checked={
            medicines?.[state.currentMedicineIndex].nameType === "Brand Name"
          }
          type="radio"
        >
          Brand Name
        </Toggle>
        <Input
          placeholder="Brand Name"
          value={medicines?.[state.currentMedicineIndex].BrandName}
          required
          disabled={
            medicines?.[state.currentMedicineIndex].nameType !== "Brand Name"
          }
          onChange={(e) => {
            dispatch({
              type: "updateMedicine",
              medicine: {
                ...medicines[state.currentMedicineIndex],
                BrandName: e.target.value,
              },
            });
          }}
        />
        <Toggle
          onClick={() => updateNameType("Generic Name")}
          checked={
            medicines?.[state.currentMedicineIndex].nameType === "Generic Name"
          }
          type="radio"
        >
          Generic Name
        </Toggle>
        <Input
          placeholder="Generic Name"
          value={medicines?.[state.currentMedicineIndex].GenericName}
          required
          disabled={
            medicines?.[state.currentMedicineIndex].nameType !== "Generic Name"
          }
          onChange={(e) => {
            dispatch({
              type: "updateMedicine",
              medicine: {
                ...medicines[state.currentMedicineIndex],
                GenericName: e.target.value,
              },
            });
          }}
        />
        <span>Strength</span>
        <Input
          placeholder="Strength"
          value={medicines?.[state.currentMedicineIndex].Strength}
          onChange={(e) => {
            dispatch({
              type: "updateMedicine",
              medicine: {
                ...medicines[state.currentMedicineIndex],
                Strength: e.target.value,
              },
            });
          }}
        />
        <span className="text-right">Form</span>
        <Input
          placeholder="Form"
          value={medicines?.[state.currentMedicineIndex].Form}
          onChange={(e) => {
            dispatch({
              type: "updateMedicine",
              medicine: {
                ...medicines[state.currentMedicineIndex],
                Form: e.target.value,
              },
            });
          }}
        />
      </div>
    </div>
  );
}

function MedicineDetailsInput() {
  const { state, dispatch, isPending } = usePage();
  const medicines =
    state.prescriptions[state.currentIndex]?.["Medicine-Details"];
  const authQuantity = useMemo(() => {
    if (medicines === undefined) {
      return 0;
    }
    const medicine = medicines[state.currentMedicineIndex];
    return medicine.Quantity * (medicine.Refills + 1);
  }, [medicines, state.currentMedicineIndex]);

  return (
    <div className="grid grid-cols-[auto_1fr_auto_1fr_auto_1fr] items-center gap-2">
      <span>Sig</span>
      <Input
        className="col-span-5"
        placeholder="Sig"
        value={medicines?.[state.currentMedicineIndex]["Sig-Instruction"]}
        required
        onChange={(e) => {
          dispatch({
            type: "updateMedicine",
            medicine: {
              ...medicines[state.currentMedicineIndex],
              "Sig-Instruction": e.target.value,
            },
          });
        }}
      />
      <span>Disp Qty</span>
      <Input
        placeholder="Disp Qty"
        type="number"
        min="0"
        value={medicines?.[state.currentMedicineIndex].Quantity}
        onChange={(e) => {
          dispatch({
            type: "updateMedicine",
            medicine: {
              ...medicines[state.currentMedicineIndex],
              Quantity: e.target.value === "" ? 0 : parseInt(e.target.value),
            },
          });
        }}
      />
      <div className="ml-3">
        <span className="mr-5 font-bold">+</span>
        <span>Refills</span>
      </div>
      <Input
        placeholder="Refills"
        type="number"
        min="0"
        value={medicines?.[state.currentMedicineIndex].Refills}
        required
        onChange={(e) => {
          dispatch({
            type: "updateMedicine",
            medicine: {
              ...medicines[state.currentMedicineIndex],
              Refills: e.target.value === "" ? 0 : parseInt(e.target.value),
            },
          });
        }}
      />
      <div className="ml-3 text-nowrap">
        <span className="mr-5 font-bold">=</span>
        <span>Auth Qty</span>
      </div>
      <Input placeholder="Auth Qty" value={authQuantity} readOnly />
      <span>Days</span>
      <Input
        placeholder="Days"
        type="number"
        min="0"
        value={medicines?.[state.currentMedicineIndex].Days}
        required
        onChange={(e) => {
          dispatch({
            type: "updateMedicine",
            medicine: {
              ...medicines[state.currentMedicineIndex],
              Days: e.target.value === "" ? 0 : parseInt(e.target.value),
            },
          });
        }}
      />
      <span className="text-right">Route</span>
      <Input
        placeholder="Route"
        value={medicines?.[state.currentMedicineIndex].Route}
        onChange={(e) => {
          dispatch({
            type: "updateMedicine",
            medicine: {
              ...medicines[state.currentMedicineIndex],
              Route: e.target.value,
            },
          });
        }}
      />
      <span className="text-right">Rx Status</span>
      {isPending ? (
        <Skeleton />
      ) : (
        <Select
          value={medicines[state.currentMedicineIndex]["Rx-Status"]}
          onValueChange={(value) => {
            dispatch({
              type: "updateMedicine",
              medicine: {
                ...medicines[state.currentMedicineIndex],
                "Rx-Status": value as MedicineStatus,
              },
            });
          }}
        >
          <SelectTrigger className="!bg-background w-full">
            <SelectValue placeholder="Rx Status" />
          </SelectTrigger>
          <SelectContent>
            {MedicineStatusSchema.options.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                {option.value}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
      <span>Additional Action</span>
      <Input
        className="col-span-3"
        placeholder="Additional Action"
        value={
          !medicines?.[state.currentMedicineIndex].Additional_Action
            ? " "
            : medicines[state.currentMedicineIndex].Additional_Action
        }
        readOnly
      />
      <div className="col-span-2 flex gap-2">
        <Toggle
          checked={medicines?.[state.currentMedicineIndex].Special_Case}
          onClick={() => {
            const newSpecialCase =
              !medicines[state.currentMedicineIndex].Special_Case;
            dispatch({
              type: "updateMedicine",
              medicine: {
                ...medicines[state.currentMedicineIndex],
                Special_Case: newSpecialCase,
                Disp_In_Pack_Size: newSpecialCase
                  ? medicines[state.currentMedicineIndex].Disp_In_Pack_Size
                  : false,
              },
            });
          }}
        >
          Special Case
        </Toggle>
        {medicines?.[state.currentMedicineIndex].Special_Case && (
          <Toggle
            checked={medicines?.[state.currentMedicineIndex].Disp_In_Pack_Size}
            onClick={() => {
              dispatch({
                type: "updateMedicine",
                medicine: {
                  ...medicines[state.currentMedicineIndex],
                  Disp_In_Pack_Size:
                    !medicines[state.currentMedicineIndex].Disp_In_Pack_Size,
                },
              });
            }}
          >
            Pack Size
          </Toggle>
        )}
      </div>
    </div>
  );
}

function MedicineInput() {
  const { state, dispatch, medicines } = usePage();

  return (
    <>
      <div className="overflow-x-auto bg-green-300/40 p-4 dark:bg-green-700/40">
        <MedicineTargetInput />
      </div>
      <div className="overflow-x-auto bg-gray-300/40 p-4 dark:bg-gray-700/40">
        <MedicineDetailsInput />
      </div>
      <div className="flex items-center gap-2 overflow-x-auto bg-green-300/40 p-4 dark:bg-green-700/40">
        <Button
          variant="secondary"
          disabled={state.currentMedicineIndex === 0}
          onClick={() => dispatch({ type: "prevMedicine" })}
        >
          <ChevronLeft />
          Previous
        </Button>
        <Progress
          className="min-w-32"
          value={
            medicines === undefined
              ? undefined
              : ((state.currentMedicineIndex + 1) / medicines.length) * 100
          }
        />
        <span className="font-bold text-lg">
          {medicines === undefined ? 0 : state.currentMedicineIndex + 1}/
          {medicines === undefined ? 0 : medicines.length}
        </span>
        <Button
          disabled={
            medicines === undefined
              ? false
              : state.currentMedicineIndex === medicines.length - 1
          }
          onClick={() => dispatch({ type: "nextMedicine" })}
        >
          Next
          <ChevronRight />
        </Button>
      </div>
    </>
  );
}

function WorkSpace() {
  const { workName } = Route.useParams();
  const { state, dispatch } = usePage();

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
    <div className="h-full w-full overflow-y-auto">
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
        <ResizablePanelGroup direction="horizontal">
          <ResizablePanel className="mr-2 flex flex-col gap-4 overflow-x-auto rounded bg-sky-300/40 p-4 dark:bg-sky-700/40">
            <PdfViewer />
            <PrescriptionNavigator />
          </ResizablePanel>
          <ResizableHandle />
          <ResizablePanel className="ml-2">
            <div className="overflow-x-auto rounded bg-yellow-300/40 p-4 dark:bg-yellow-700/40">
              <PatientInput />
            </div>
            <div className="overflow-x-auto rounded bg-pink-300/40 p-4 dark:bg-pink-700/40">
              <DoctorInput />
            </div>
            <div className="h-full overflow-x-auto rounded">
              <MedicineInput />
            </div>
          </ResizablePanel>
        </ResizablePanelGroup>
      )}
    </div>
  );
}
