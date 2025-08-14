import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { open } from "@tauri-apps/plugin-dialog";

import {
  Card,
  CardAction,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  ExternalLink,
  Archive,
  Trash2,
  Search,
  Printer,
  FolderUp,
  FolderPlus,
  FileText,
  Clock,
  EllipsisVertical,
  FolderPen,
  ArrowUp,
  Loader2,
  ChevronDown,
  FileUp,
} from "lucide-react";
import ErrorInput from "@/components/error-input";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectGroup,
  SelectItem,
} from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Progress } from "@/components/ui/progress";
import { formatDistanceToNow } from "date-fns";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useReducer,
  useRef,
  useState,
} from "react";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";

import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  archiveWork,
  createWork,
  deleteWork,
  loadWorks,
  renameWork,
  type Work,
} from "@/api/storage";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogFooter,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { cn } from "@/lib/utils";
import { Link } from "@tanstack/react-router";
import { downloadWork } from "@/api/agent";
import { AgentError } from "@/api/errors";
import { error, info } from "@tauri-apps/plugin-log";
import { usePendingOverlay } from "@/components/pending-overlay";
import { scannerDeviceType, useScanner } from "@/hooks/use-scanner";
import { v4 as uuidv4 } from "uuid";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import type { Device } from "dwt/dist/types/WebTwain.Acquire";
import * as FileSystem from "@/api/file-system";
import { useAuthStore } from "@/store/auth-store";
import { authFetch, raiseForStatus } from "@/api";
import { VITE_DOCTOR_HOST } from "@/utils/env";
import { Checkbox } from "@/components/ui/checkbox";
import { useSettingsStore } from "@/store/settings-store";

export const Route = createFileRoute("/(authenticated)/")({
  component: Page,
});

const DOCTOR_UPLOAD_URL = new URL("/api/doctors/upload/", VITE_DOCTOR_HOST);
const DOCTOR_UPLOAD_TIMEOUT_MS = 60_000;

type State = {
  works: Map<string, Work>;
  searchTerm: string;
  sortBy: keyof Work;
  sortOrder: "asc" | "desc";
  isLoadingWorks: boolean;
};

type Action =
  | { type: "SET_WORKS"; works: Map<string, Work> }
  | { type: "SET_SEARCH_TERM"; searchTerm: string }
  | { type: "SET_SORT_BY"; sortBy: keyof Work }
  | { type: "SET_SORT_ORDER"; sortOrder: "asc" | "desc" }
  | { type: "SET_IS_LOADING_WORKS"; value: boolean };

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "SET_WORKS":
      return { ...state, works: action.works };
    case "SET_SEARCH_TERM":
      return { ...state, searchTerm: action.searchTerm };
    case "SET_SORT_BY":
      return { ...state, sortBy: action.sortBy };
    case "SET_SORT_ORDER":
      return { ...state, sortOrder: action.sortOrder };
    case "SET_IS_LOADING_WORKS":
      return { ...state, isLoadingWorks: action.value };
    default:
      return state;
  }
}
const PageContext = createContext<{
  state: State;
  dispatch: React.Dispatch<Action>;
  refreshWorks: () => Promise<void>;
} | null>(null);

function PageProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(reducer, {
    works: new Map<string, Work>(),
    searchTerm: "",
    sortBy: "name",
    sortOrder: "asc",
    isLoadingWorks: false,
  });

  const refreshWorks = useCallback(async () => {
    dispatch({ type: "SET_IS_LOADING_WORKS", value: true });

    try {
      const works = await loadWorks({
        searchTerm: state.searchTerm,
        sortBy: state.sortBy,
        sortOrder: state.sortOrder,
      });
      dispatch({
        type: "SET_WORKS",
        works: new Map(Array.from(works).map((w) => [w.name, w])),
      });
    } finally {
      dispatch({ type: "SET_IS_LOADING_WORKS", value: false });
    }
  }, [state.searchTerm, state.sortBy, state.sortOrder]);

  useEffect(() => {
    (async () => {
      await refreshWorks();
    })();
  }, [refreshWorks]);

  return (
    <PageContext.Provider
      value={{
        state,
        dispatch,
        refreshWorks,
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

function SearchToolBar() {
  const { state, dispatch } = usePage();

  const switchId = useId();

  return (
    <div className="shrink-0 bg-background">
      <div className="flex w-full items-center gap-4">
        <div className="relative min-w-0 flex-1">
          <span className="absolute inset-y-0 left-0 flex items-center pl-3">
            <Search className="h-4 w-4 text-muted-foreground" />
          </span>
          <Input
            type="search"
            placeholder="Search..."
            className="w-full pl-10"
            value={state.searchTerm}
            onChange={(e) =>
              dispatch({ type: "SET_SEARCH_TERM", searchTerm: e.target.value })
            }
          />
        </div>

        <div className="flex items-center gap-2 whitespace-nowrap">
          <Label className="text-muted-foreground">Sort By</Label>
          <Select
            value={state.sortBy}
            onValueChange={(value) =>
              dispatch({ type: "SET_SORT_BY", sortBy: value as keyof Work })
            }
          >
            <SelectTrigger className="cursor-pointer">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                <SelectItem value="name">Name</SelectItem>
                <SelectItem value="timeUpdated">Time Updated</SelectItem>
                <SelectItem value="numPrescriptions">
                  Number of Prescriptions
                </SelectItem>
                <SelectItem value="numCompletedPrescriptions">
                  Number of Completed Prescriptions
                </SelectItem>
              </SelectGroup>
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center gap-x-2 whitespace-nowrap">
          <Label htmlFor="descending" className="text-muted-foreground">
            Descending
          </Label>
          <Switch
            id={switchId}
            className="cursor-pointer"
            onCheckedChange={(checked) =>
              dispatch({
                type: "SET_SORT_ORDER",
                sortOrder: checked ? "desc" : "asc",
              })
            }
          />
        </div>
      </div>
    </div>
  );
}

function WorkItem({
  name,
  numPrescriptions,
  numCompletedPrescriptions,
  timeUpdated,
}: Work) {
  const { state, refreshWorks } = usePage();

  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [isPending, setIsPending] = useState(false);

  const error = useMemo(() => {
    if (newName === name) {
      return "New name cannot be the same as the old name.";
    }
    if (state.works.has(newName)) {
      return "A work with this name already exists.";
    }
    return "";
  }, [name, newName, state.works]);

  const disableSubmit = useMemo(() => {
    return isPending || newName === "" || error !== "";
  }, [isPending, newName, error]);

  async function onSubmit() {
    setIsPending(true);

    const promise = renameWork(name, newName).then(refreshWorks);

    toast.promise(promise, {
      loading: `Renaming work from '${name}' to '${newName}'...`,
      success: `Work '${name}' has been renamed to '${newName}' successfully.`,
      error: `Something went wrong while renaming work from '${name}' to '${newName}'. Please try again later.`,
    });

    try {
      await promise;
    } catch (e) {
      console.error(e);
    } finally {
      setIsPending(false);
      setNewName("");
      setIsDialogOpen(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <AlertDialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
          <AlertDialogTitle />
          <AlertDialogContent>
            <ErrorInput
              placeholder="New Work Name"
              required
              error={error}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => {
                if (disableSubmit || e.key !== "Enter") {
                  return;
                }
                onSubmit();
              }}
            />
            <AlertDialogFooter>
              <AlertDialogCancel onClick={() => setNewName("")}>
                Cancel
              </AlertDialogCancel>
              <AlertDialogAction disabled={disableSubmit} onClick={onSubmit}>
                Rename
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>

        <Tooltip delayDuration={500}>
          <TooltipTrigger asChild>
            <CardTitle className="overflow-hidden truncate whitespace-nowrap text-2xl">
              {name}
            </CardTitle>
          </TooltipTrigger>
          <TooltipContent>{name}</TooltipContent>
        </Tooltip>

        <CardAction className="flex items-center gap-x-2">
          <Button className="bg-primary" disabled={isPending} asChild>
            <Link to={"/workspace/$workName"} params={{ workName: name }}>
              <ExternalLink />
              Open
            </Link>
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" disabled={isPending}>
                <EllipsisVertical />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              <DropdownMenuItem
                className="cursor-pointer"
                onClick={() => setIsDialogOpen(true)}
              >
                <FolderPen className="text-inherit" />
                Rename
              </DropdownMenuItem>
              <DropdownMenuItem
                className="cursor-pointer"
                onClick={async () => {
                  setIsPending(true);

                  const promise = archiveWork(name);

                  toast.promise(promise, {
                    loading: `Archiving work '${name}'...`,
                    success: `Work '${name}' has been archived successfully.`,
                    error: `Something went wrong while archiving work '${name}'. Please try again later.`,
                  });

                  try {
                    await promise;
                  } catch (e) {
                    console.error(e);
                  } finally {
                    setIsPending(false);
                  }
                }}
              >
                <Archive className="text-inherit" />
                Archive
              </DropdownMenuItem>
              <DropdownMenuItem
                className="cursor-pointer text-destructive"
                onClick={async () => {
                  const promise = deleteWork(name).then(refreshWorks);

                  toast.promise(promise, {
                    loading: `Deleting work '${name}'...`,
                    success: `Work '${name}' has been deleted successfully.`,
                    error: `Something went wrong while deleting work '${name}'. Please try again later.`,
                  });

                  try {
                    await promise;
                  } catch (e) {
                    console.error(e);
                  } finally {
                    setIsPending(false);
                  }
                }}
              >
                <Trash2 className="text-inherit" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-y-3">
        <div className="flex items-center gap-x-3">
          <FileText />
          <div className="flex gap-x-1">
            <p className="font-bold">{numPrescriptions}</p>
            <p>Prescriptions</p>
          </div>
        </div>
        <div className="flex items-center gap-x-3">
          <Clock />
          <div className="flex w-full items-center gap-x-1">
            <p>Updated</p>
            <p className="font-bold">
              {formatDistanceToNow(timeUpdated, {
                addSuffix: true,
              })}
            </p>
          </div>
        </div>
      </CardContent>
      <CardFooter>
        <div className="w-full space-y-1.5">
          <div className="flex justify-between text-sm">
            <Label className="text-muted-foreground">Completed</Label>
            <p className="font-bold">
              {numCompletedPrescriptions}/{numPrescriptions}
            </p>
          </div>
          <Progress
            value={(numCompletedPrescriptions / numPrescriptions) * 100}
            className="w-full"
          />
        </div>
      </CardFooter>
    </Card>
  );
}

function WorkItemContainer() {
  const { state } = usePage();

  const ref = useRef<HTMLDivElement>(null);
  const [showScrollTop, setShowScrollTop] = useState(false);

  useEffect(() => {
    if (!ref.current) {
      return;
    }

    function listener() {
      setShowScrollTop(ref.current !== null && ref.current.scrollTop > 0);
    }

    ref.current.addEventListener("scroll", listener);

    return () => {
      ref.current?.removeEventListener("scroll", listener);
    };
  }, []);

  const pendingClassName =
    "-translate-1/2 absolute top-1/2 left-1/2 flex flex-col items-center justify-center gap-y-2 text-center text-muted-foreground";

  return (
    <ScrollArea
      ref={ref}
      className="flex-grow overflow-y-auto rounded-md border bg-sidebar p-4"
    >
      {state.works.size === 0 && !state.isLoadingWorks ? (
        <div className={pendingClassName}>
          <FileText className="size-20" />
          No works found. <br />
          Create a new work to get started.
        </div>
      ) : state.isLoadingWorks ? (
        <div className={cn(pendingClassName, "gap-y-0")}>
          <Loader2 className="size-10 animate-spin" />
          Loading works...
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
          {Array.from(state.works.values()).map((work) => (
            <WorkItem key={work.name} {...work} />
          ))}
        </div>
      )}

      {showScrollTop && (
        <Button
          onClick={() => ref.current?.scrollTo({ top: 0, behavior: "smooth" })}
          size="icon"
          className="-translate-x-1/2 sticky bottom-0 left-1/2 rounded-full shadow-md"
        >
          <ArrowUp />
        </Button>
      )}
    </ScrollArea>
  );
}

function WorkItemAdder() {
  const { state, refreshWorks } = usePage();

  const [workName, setWorkName] = useState("");
  const [isPending, setIsPending] = useState(false);

  const error = useMemo(() => {
    if (state.works.has(workName)) {
      return "Work name already exists.";
    }
    return "";
  }, [workName, state.works]);

  const disableSubmit = useMemo(() => {
    return isPending || workName === "" || error !== "";
  }, [isPending, workName, error]);

  async function onSubmit() {
    setIsPending(true);
    const promise = createWork(workName).then(refreshWorks);

    toast.promise(promise, {
      loading: `Creating work '${workName}'...`,
      success: `Work '${workName}' has been created successfully.`,
      error: `Something went wrong while creating work '${workName}'. Please try again later.`,
    });

    try {
      await promise;
    } catch (e) {
      console.error(e);
    } finally {
      setIsPending(false);
      setWorkName("");
    }
  }
  return (
    <Popover>
      <PopoverTrigger asChild>
        <Button className="cursor-pointer">
          <FolderPlus />
          <span>Add Work</span>
        </Button>
      </PopoverTrigger>
      <PopoverContent>
        <div className="flex flex-col gap-y-4">
          <ErrorInput
            placeholder="Work Name"
            required
            error={error}
            disabled={isPending}
            onChange={(e) => setWorkName(e.target.value)}
            onKeyDown={(e) => {
              if (disableSubmit || e.key !== "Enter") {
                return;
              }
              onSubmit();
            }}
          />
          <Button
            className="w-full cursor-pointer content-center"
            disabled={disableSubmit}
            onClick={onSubmit}
          >
            {isPending ? (
              <div className="flex items-center">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                <span>Creating...</span>
              </div>
            ) : (
              <span>Add</span>
            )}
          </Button>
        </div>
      </PopoverContent>
    </Popover>
  );
}

export default function Page() {
  const { dispatch } = usePendingOverlay();
  const navigate = useNavigate();
  const { scanner } = useScanner();
  const [devices, setDevices] = useState<Device[]>([]);
  const user = useAuthStore((state) => state.user);
  const [uploadingDoctor, setUploadingDoctor] = useState(false);
  const defaultDeleteInbound = useSettingsStore(
    (store) => store.defaultValues.deleteInbound,
  );

  const [inboundCount, setInboundCount] = useState(1);
  const [deleteInbound, setDeleteInbound] = useState(defaultDeleteInbound);
  const deleteInboundId = useId();

  useEffect(() => {
    setDeleteInbound(defaultDeleteInbound);
  }, [defaultDeleteInbound]);

  useEffect(() => {
    (async () => {
      setDevices((await scanner?.GetDevicesAsync(scannerDeviceType)) ?? []);
    })();
  }, [scanner]);

  async function scan(deviceIndex: number) {
    const workName = `Scanned_${uuidv4().slice(0, 8)}`;

    const promise = createWork(workName);
    toast.promise(createWork(workName), {
      loading: `Creating work '${workName}'...`,
    });

    await promise;

    await navigate({
      to: "/workspace/$workName",
      params: { workName },
      search: { scannerDeviceIndex: deviceIndex },
    });
  }

  async function loadInbound(all: boolean) {
    let count: number | undefined;
    if (!all) {
      count = inboundCount;
    }

    dispatch({ type: "setShowPendingOverlay", value: true });

    try {
      const workName = await downloadWork({
        inboundCount: count,
        deleteInbound,
      });

      toast.success(`Inbound prescriptions has been loaded successfully.`);
      await navigate({
        to: "/workspace/$workName",
        params: { workName },
      });
    } catch (e) {
      if (e instanceof AgentError) {
        toast.error(e.message);
        throw e;
      }
      toast.error(`Something went wrong while loading inbound prescriptions.`);
      error(`Downloading inbound prescriptions failed: ${e}`);
      throw e;
    } finally {
      dispatch({
        type: "setShowPendingOverlay",
        value: false,
      });
    }
  }

  return (
    <PageProvider>
      <div className="flex min-h-full flex-col gap-y-4">
        <SearchToolBar />
        <WorkItemContainer />

        <div className="shrink-0 bg-background">
          <div className="flex justify-end gap-x-4">
            <Button
              disabled={uploadingDoctor}
              variant="outline"
              onClick={async () => {
                if (!user) {
                  throw new Error(
                    "Cannot upload doctor data while the user is not logged in.",
                  );
                }

                const path = await open({
                  filters: [
                    {
                      name: "CSV",
                      extensions: ["csv"],
                    },
                  ],
                  directory: false,
                });

                if (!path) {
                  return;
                }

                const content = await FileSystem.readText(path);
                const file = new Blob([content], { type: "text/csv" });

                const formData = new FormData();
                formData.append("pharmacy_id", user.accountId);
                formData.append("file", file);

                async function send() {
                  await new Promise((resolve) => setTimeout(resolve, 3000));
                  const response = await authFetch(DOCTOR_UPLOAD_URL, {
                    method: "POST",
                    body: formData,
                    signal: AbortSignal.timeout(DOCTOR_UPLOAD_TIMEOUT_MS),
                  });

                  raiseForStatus(response);
                }

                setUploadingDoctor(true);
                info("Uploading doctor data...");

                const promise = send();
                toast.promise(promise, {
                  loading: "Uploading doctor data...",
                  success: "Doctor data has been uploaded successfully.",
                  error:
                    "Something went wrong while uploading doctor data. Please try again later.",
                });

                try {
                  await promise;
                } finally {
                  setUploadingDoctor(false);
                }
              }}
            >
              <FileUp />
              Upload Doctor Data
            </Button>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" disabled={!scanner}>
                  <Printer />
                  Scan Prescriptions
                  <ChevronDown />
                </Button>
              </DropdownMenuTrigger>

              <DropdownMenuContent>
                <DropdownMenuLabel>Select Scanner</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {devices?.map((device, i) => (
                  <DropdownMenuItem
                    key={device.displayName}
                    onClick={() => scan(i)}
                  >
                    {device.displayName}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>

            <Popover
              onOpenChange={(open) =>
                !open && setDeleteInbound(defaultDeleteInbound)
              }
            >
              <PopoverTrigger asChild>
                <Button variant="outline">
                  <FolderUp />
                  Load Inbound Prescriptions
                  <ChevronDown />
                </Button>
              </PopoverTrigger>
              <PopoverContent className="flex flex-col justify-center gap-6">
                <div className="flex gap-2">
                  <Label htmlFor={deleteInboundId}>Delete Inbound</Label>
                  <Checkbox
                    id={deleteInboundId}
                    checked={deleteInbound}
                    onCheckedChange={(value) => setDeleteInbound(!!value)}
                  />
                </div>

                <div className="flex flex-col gap-2">
                  <Label>Number of Prescriptions</Label>
                  <Input
                    min="1"
                    type="number"
                    value={inboundCount.toString()}
                    onInput={(e) => {
                      if (e.currentTarget.value === "") {
                        e.currentTarget.value = "1";
                      }

                      let value = Math.floor(e.currentTarget.valueAsNumber);
                      if (value < 1) {
                        value = 1;
                      }
                      setInboundCount(value);
                    }}
                  />
                </div>

                <div className="flex flex-col gap-2">
                  <Button onClick={async () => await loadInbound(false)}>
                    {inboundCount} Prescriptions
                  </Button>
                  <Button onClick={async () => await loadInbound(true)}>
                    All Prescriptions
                  </Button>
                </div>
              </PopoverContent>
            </Popover>
            <WorkItemAdder />
          </div>
        </div>
      </div>
    </PageProvider>
  );
}
