import Checkbox from "@/components/checkbox";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleX,
  Pill,
  Plus,
  Slash,
  Trash2,
  X,
} from "lucide-react";
import { useWorkspace } from "./-context";
import { Progress } from "@/components/ui/progress";
import { AutocompleteInput, Input, Skeleton } from "./-components";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  type Medicine,
  MedicineSchema,
  MedicineSelectionSchema,
  type MedicineStatus,
  MedicineStatusSchema,
} from "@/api/storage";
import { useId, useMemo, useState } from "react";
import { useAuthStore } from "@/stores/auth";
import {
  search as searchMedicines,
  type SearchResult as MedicineSearchResult,
  toStandardForm,
  type StandardForm,
} from "@/api/drug";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";

const SEARCH_MIN_LENGTH = 3;

function MedicineTargetInput() {
  const user = useAuthStore((state) => state.user);
  const { dispatch, medicine } = useWorkspace();
  const [searchResults, setSearchResults] = useState<MedicineSearchResult>([]);
  const [standardForm, setStandardForm] = useState<StandardForm | null>(null);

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
      similarity: result.similarity,
    }));
  }, [searchResults, medicine]);

  const brandChoices = useMemo(() => {
    if (medicine === null) {
      return [];
    }

    return searchResults.map((result) => ({
      label: `${result.genericName} (${result.drug})`,
      value: result.brandName,
      similarity: result.similarity,
    }));
  }, [searchResults, medicine]);

  const formChoices = useMemo(() => {
    if (standardForm === null) {
      return [];
    }

    return [
      {
        label: standardForm.standardForm,
        value: standardForm.standardForm,
        similarity: standardForm.score,
      },
    ];
  }, [standardForm]);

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
      setStandardForm(await toStandardForm(form));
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
        FormSimilarity: result.similarity,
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
          similarity={medicine?.FormSimilarity}
          filter={() => true}
          onChoice={(choice) => {
            update("Form", choice.value);
            update("FormSimilarity", choice.similarity);
          }}
        />
      </div>
    </div>
  );
}

function MedicineDetailsInput() {
  const { state, dispatch, medicine } = useWorkspace();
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
  const { state, dispatch, prescription } = useWorkspace();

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

export default function MedicineInput() {
  const { state, dispatch, prescription, medicine } = useWorkspace();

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
