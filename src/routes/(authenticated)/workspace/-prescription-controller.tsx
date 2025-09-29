import { send as sendTelemetry } from "@/api/telemetry";

import {
  AdjudicationDecisionSchema,
  clearWork,
  deletePrescription,
  extractPrescriptionAndSave,
  getExtraction,
  type Prescription,
} from "@/api/storage";
import { toast } from "sonner";
import { error } from "@tauri-apps/plugin-log";
import { useId, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  ChevronDown,
  CircleAlert,
  FileUp,
  Plus,
  RotateCcw,
  Trash2,
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
  DropdownMenuItem,
} from "@/components/ui/dropdown-menu";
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
import { readBytes } from "@/api/file-system";
import { Tooltip, TooltipContent } from "@/components/ui/tooltip";
import { TooltipTrigger } from "@radix-ui/react-tooltip";
import { upload } from "@/api/agent";
import {
  AgentError,
  NotAvailableError,
  RateLimitError,
  UnauthorizedError,
} from "@/api/errors";
import { usePendingOverlay } from "@/components/pending-overlay";
import { useSettingsStore } from "@/stores/settings";
import { useAuthStore } from "@/stores/auth";
import { useWorkspace } from "./-context";
import PrescriptionAdder from "./-prescription-adder";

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
  const { state, dispatch } = useWorkspace();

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

interface SubmitControllerProps {
  workName: string;
}

function SubmitController({ workName }: SubmitControllerProps) {
  const { state, dispatch, prescription, save } = useWorkspace();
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

interface PrescriptionControllerProps {
  workName: string;
}

export default function PrescriptionController({
  workName,
}: PrescriptionControllerProps) {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const { state, prescription, dispatch } = useWorkspace();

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
              workName={workName}
              onFiles={async (files) => {
                if (!user) {
                  throw new Error(
                    "Cannot add prescriptions when the user is not logged in.",
                  );
                }

                dispatch({ type: "SET_IS_ADDING_PRESCRIPTIONS", value: true });

                const errors: Error[] = [];
                let shouldLogout = false;

                const promise = (async () => {
                  for (const file of files) {
                    const [prescription, e] = await extractPrescriptionAndSave(
                      file,
                      workName,
                      user,
                    );

                    dispatch({ type: "ADD", prescription });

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
                })();

                toast.promise(promise, {
                  loading: "Extracting prescriptions...",
                });

                try {
                  await promise;
                } finally {
                  dispatch({
                    type: "SET_IS_ADDING_PRESCRIPTIONS",
                    value: false,
                  });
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

                dispatch({
                  type: "SET_SHOW_SKELETON",
                  value: true,
                });

                const promise = (async () => {
                  const bytes = await readBytes(
                    state.prescriptions[state.currentIndex].originalImagePath,
                  );

                  const [extracted, e] = await extractPrescriptionAndSave(
                    new File([bytes], prescription.name),
                    workName,
                    user,
                    { reExtract: true },
                  );

                  dispatch({
                    type: "UPDATE",
                    prescription: {
                      ...(e === null ? extracted : prescription),
                      status: "reviewed",
                    },
                  });

                  dispatch({
                    type: "NAVIGATE_MEDICINE",
                    index: 0,
                  });

                  if (e !== null) {
                    throw e;
                  }
                })();

                toast.promise(promise, {
                  loading: `Extracting prescription '${prescription.name}' again...`,
                });

                try {
                  await promise;
                } catch (e) {
                  if (e instanceof UnauthorizedError) {
                    logout();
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
                      `Something went wrong while extracting prescription '${prescription.name}'. Please try again later.`,
                    );
                    throw e;
                  }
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

                  const promise = (async () => {
                    const prescriptions = [...state.prescriptions];

                    dispatch({
                      type: "RESET",
                    });

                    // after reset, value of isLoadingPrescriptions and showSkeleton are true
                    dispatch({
                      type: "SET_IS_LOADING_PRESCRIPTIONS",
                      value: false,
                    });

                    dispatch({
                      type: "SET_IS_ADDING_PRESCRIPTIONS",
                      value: true,
                    });

                    let i = 0;
                    const errors: Error[] = [];
                    let shouldLogout = false;
                    for (const p of prescriptions) {
                      const bytes = await readBytes(p.originalImagePath);

                      const [extracted, e] = await extractPrescriptionAndSave(
                        new File([bytes], p.name),
                        workName,
                        user,
                        { reExtract: true },
                      );

                      dispatch({
                        type: "ADD",
                        prescription: {
                          ...(e === null ? extracted : p),
                          status: i === 0 ? "reviewed" : "notReviewed",
                        },
                      });

                      if (i === 0) {
                        dispatch({
                          type: "SET_SHOW_SKELETON",
                          value: false,
                        });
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
                          `Something went wrong while extracting prescription '${p.name}'. Please try again later.`,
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
                        "Failed to extract all prescriptions again.",
                      );
                    }
                  })();

                  toast.promise(promise, {
                    loading: "Extracting all prescriptions again...",
                  });

                  try {
                    await promise;
                  } finally {
                    dispatch({
                      type: "NAVIGATE_MEDICINE",
                      index: 0,
                    });

                    dispatch({
                      type: "SET_IS_ADDING_PRESCRIPTIONS",
                      value: false,
                    });

                    dispatch({
                      type: "SET_SHOW_SKELETON",
                      value: false,
                    });
                  }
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

      <SubmitController workName={workName} />
    </div>
  );
}
