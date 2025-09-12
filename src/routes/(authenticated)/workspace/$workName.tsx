import { createFileRoute } from "@tanstack/react-router";
import { getCurrentWindow } from "@tauri-apps/api/window";

import { extractPrescriptionAndSave, type Prescription } from "@/api/storage";
import { toast } from "sonner";
import { error } from "@tauri-apps/plugin-log";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { exit } from "@tauri-apps/plugin-process";
import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable";
import { Separator } from "@/components/ui/separator";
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
import {
  NotAvailableError,
  RateLimitError,
  UnauthorizedError,
} from "@/api/errors";
import { usePrescriptionStore } from "@/stores/prescription";
import { useAuthStore } from "@/stores/auth";
import { useWorkspace, WorkspaceProvider } from "./-context";
import PdfViewer from "./-pdf-viewer";
import PatientInput from "./-patient-input";
import { DoctorInput } from "./-doctor-input";
import PrescriptionAdder from "./-prescription-adder";
import MedicineInput from "./-medicine-input";
import PrescriptionController from "./-prescription-controller";
import PrescriptionNavigator from "./-prescription-navigator";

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

function Page() {
  const { workName } = Route.useParams();

  return (
    <WorkspaceProvider workName={workName}>
      <WorkSpace />
    </WorkspaceProvider>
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

  const { state, prescription, dispatch, load, save, scan } = useWorkspace();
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
          workName={workName}
          onFiles={async (files) => {
            if (!user) {
              throw new Error("Cannot add prescriptions when not logged in.");
            }
            dispatch({ type: "SET_SHOW_SKELETON", value: true });
            dispatch({ type: "SET_IS_ADDING_PRESCRIPTIONS", value: true });

            let i = 0;
            const errors: Error[] = [];
            let shouldLogout = false;

            const promise = (async () => {
              for (const file of files) {
                const [prescription, e] = await extractPrescriptionAndSave(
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
                    `Something went wrong while extracting prescription '${file.name}'. Please try again later.`,
                  );
                  errors.push(e);
                }
              }

              if (shouldLogout) {
                logout();
              }

              if (errors.length > 0) {
                throw new AggregateError(
                  errors,
                  "Failed to add prescriptions.",
                );
              }
            })();

            toast.promise(promise, {
              loading: "Extracting prescriptions...",
            });

            try {
              await promise;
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
          <PrescriptionController workName={workName} />
        </div>
      )}
    </div>
  );
}
