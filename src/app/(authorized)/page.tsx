"use client";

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
import { formatDistanceToNow, set } from "date-fns";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useEffect, useMemo, useRef, useState, useTransition } from "react";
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
  fetchWorkMetadata,
  type WorkMetadata,
} from "../actions/storage";

export default function Page() {
  const [works, setWorks] = useState<Map<string, WorkMetadata>>(new Map());

  const [searchTerm, setSearchTerm] = useState("");
  const [sortBy, setSortBy] = useState<keyof WorkMetadata>("name");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [isFetchingWorks, startFetchingWorks] = useTransition();

  useEffect(() => {
    startFetchingWorks(async () => {
      const works = await fetchWorkMetadata({
        searchTerm,
        sortBy,
        sortOrder,
      });
      setWorks(new Map(Array.from(works).map((w) => [w.name, w])));
    });
  }, [searchTerm, sortBy, sortOrder]);

  function SearchToolBar() {
    return (
      <div className="shrink-0 bg-background py-4">
        <div className="flex w-full items-center gap-4">
          <div className="relative min-w-0 flex-1">
            <span className="absolute inset-y-0 left-0 flex items-center pl-3">
              <Search className="h-4 w-4 text-muted-foreground" />
            </span>
            <Input
              type="search"
              placeholder="Search..."
              className="w-full pl-10"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <div className="flex items-center gap-2 whitespace-nowrap">
            <Label className="text-muted-foreground">Sort By</Label>
            <Select
              value={sortBy}
              onValueChange={(value) => setSortBy(value as typeof sortBy)}
            >
              <SelectTrigger className="cursor-pointer">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  <SelectItem value="name">Name</SelectItem>
                  <SelectItem value="timeUpdated">Time Updated</SelectItem>
                  <SelectItem value="numDocuments">
                    Number of Documents
                  </SelectItem>
                  <SelectItem value="numCompletedDocuments">
                    Number of Completed Documents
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
              id="descending"
              className="cursor-pointer"
              onCheckedChange={(checked) =>
                setSortOrder(checked ? "desc" : "asc")
              }
            />
          </div>
        </div>
      </div>
    );
  }

  function WorkItem({
    name,
    numDocuments,
    numCompletedDocuments,
    timeUpdated,
  }: WorkMetadata) {
    const [isPending, setIsPending] = useState(false);

    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-2xl">{name}</CardTitle>
          <CardAction className="flex items-center gap-x-2">
            <Button className="cursor-pointer bg-primary" disabled={isPending}>
              <ExternalLink />
              Open
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="cursor-pointer"
                  disabled={isPending}
                >
                  <EllipsisVertical />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuItem className="cursor-pointer">
                  <FolderPen className="text-inherit" />
                  Rename
                </DropdownMenuItem>
                <DropdownMenuItem
                  className="cursor-pointer"
                  onClick={() => {
                    toast.promise(
                      async () => {
                        setIsPending(true);
                        try {
                          await archiveWork(name);
                        } finally {
                          setIsPending(false);
                        }
                      },
                      {
                        loading: `Archiving work '${name}'...`,
                        success: `Work '${name}' archived successfully.`,
                        error: `Something went wrong while archiving work '${name}'. Please try again later.`,
                      },
                    );
                  }}
                >
                  <Archive className="text-inherit" />
                  Archive
                </DropdownMenuItem>
                <DropdownMenuItem
                  className="cursor-pointer text-destructive"
                  onClick={() => {
                    toast.promise(
                      async () => {
                        try {
                          await deleteWork(name);
                          works.delete(name);
                          setWorks(new Map(works));
                        } finally {
                          setIsPending(false);
                        }
                      },
                      {
                        loading: `Deleting work '${name}'...`,
                        success: `Work '${name}' deleted successfully.`,
                        error: `Something went wrong while deleting work '${name}'. Please try again later.`,
                      },
                    );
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
              <p className="font-bold">{numDocuments}</p>
              <p>Documents</p>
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
                {numCompletedDocuments}/{numDocuments}
              </p>
            </div>
            <Progress
              value={(numCompletedDocuments / numDocuments) * 100}
              className="w-full"
            />
          </div>
        </CardFooter>
      </Card>
    );
  }

  function WorkItemContainer() {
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

    return (
      <ScrollArea
        ref={ref}
        className="flex-grow overflow-y-auto rounded-md border bg-sidebar p-4"
      >
        <div className="grid grid-cols-4 gap-4">
          {Array.from(works.values()).map((work) => (
            <WorkItem key={work.name} {...work} />
          ))}
        </div>

        {showScrollTop && (
          <Button
            onClick={() =>
              ref.current?.scrollTo({ top: 0, behavior: "smooth" })
            }
            size="icon"
            className="-translate-x-1/2 sticky bottom-0 left-1/2 cursor-pointer rounded-full shadow-md"
          >
            <ArrowUp />
          </Button>
        )}
      </ScrollArea>
    );
  }

  function WorkItemAdder() {
    const [workName, setWorkName] = useState("");
    const [error, setError] = useState("");
    const [isPending, startTransition] = useTransition();
    const disableSubmit = useMemo(() => {
      return isPending || workName === "" || error !== "";
    }, [isPending, workName, error]);

    async function onSubmit() {
      startTransition(async () => {
        let work: WorkMetadata;
        try {
          work = await createWork(workName);
        } catch (e) {
          console.error(e);
          toast.error(
            `Something went wrong while creating work '${workName}'. Please try again later.`,
          );
          return;
        }
        works.set(workName, work);
        setWorks(new Map(works));
        toast.success(`Work '${workName}' created successfully.`);
      });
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
              onChange={(e) => {
                const value = e.target.value;
                setWorkName(value);

                if (works.has(value)) {
                  setError(`Work '${value}' already exists.`);
                  return;
                }

                setError("");
              }}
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

  return (
    <div className="flex min-h-full flex-col">
      <SearchToolBar />
      <WorkItemContainer />

      <div className="shrink-0 bg-background py-4">
        <div className="flex justify-end gap-x-4">
          <Button
            variant="outline"
            className="cursor-pointer"
            onClick={() => toast.error("This feature is not implemented yet")}
          >
            <Printer />
            <span>Scan Prescriptions</span>
          </Button>
          <Button variant="outline" className="cursor-pointer">
            <FolderUp />
            <span>Load Inbound Prescriptions</span>
          </Button>
          <WorkItemAdder />
        </div>
      </div>
    </div>
  );
}
