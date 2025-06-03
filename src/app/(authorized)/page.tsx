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
} from "lucide-react";
import { Input } from "@/components/ui/input";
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

interface WorkItemProps {
  name: string;
  numDocuments: number;
  lastUpdatedAt: Date;
  progress: number;
}

function WorkItem({
  name,
  numDocuments,
  lastUpdatedAt,
  progress,
}: WorkItemProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-2xl">{name}</CardTitle>
        <CardAction>
          <Button className="cursor-pointer bg-primary">
            <ExternalLink />
            Open
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col space-y-3">
        <div className="flex space-x-1">
          <FileText className="mr-2" />
          <p className="font-bold">{numDocuments}</p>
          <p>Documents</p>
        </div>
        <div className="flex space-x-1">
          <Clock className="mr-2" />
          <p>Updated</p>
          <p className="font-bold">
            {formatDistanceToNow(lastUpdatedAt, { addSuffix: true })}
          </p>
        </div>
      </CardContent>
      <CardFooter className="flex space-x-3">
        <div className="w-full space-y-1">
          <div className="flex justify-between text-muted-foreground text-sm">
            <Label>Completed</Label>
            <span>{progress}%</span>
          </div>
          <Progress value={progress} className="w-full" />
        </div>
        <Button variant="outline" className="cursor-pointer">
          <Archive />
          Archive
        </Button>
        <Button variant="destructive" className="cursor-pointer">
          <Trash2 />
          Delete
        </Button>
      </CardFooter>
    </Card>
  );
}

export default function Page() {
  const workItems = Array.from({ length: 20 }, (_, index) => ({
    name: `Work ${index + 1}`,
    numDocuments: 10,
    lastUpdatedAt: new Date(),
    progress: 50,
  }));

  return (
    <div className="flex h-full flex-col">
      <div className="shrink-0 bg-background py-4">
        <div className="flex space-x-7">
          <div className="relative w-full">
            <span className="absolute inset-y-0 left-0 flex items-center pl-3">
              <Search className="h-4 w-4 text-muted-foreground" />
            </span>
            <Input type="search" placeholder="Search..." className="pl-10" />
          </div>
          <div className="flex w-[180px] space-x-2">
            <Label className="text-muted-foreground">
              <span className="text-nowrap">Sort By</span>
            </Label>
            <Select value="0">
              <SelectTrigger className="cursor-pointer">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  <SelectItem value="0" className="cursor-pointer">
                    Name
                  </SelectItem>
                  <SelectItem value="1" className="cursor-pointer">
                    Number of Documents
                  </SelectItem>
                  <SelectItem value="2" className="cursor-pointer">
                    Time Updated
                  </SelectItem>
                  <SelectItem value="3" className="cursor-pointer">
                    Progress
                  </SelectItem>
                </SelectGroup>
              </SelectContent>
            </Select>
          </div>
          <div className="flex items-center space-x-2">
            <Label htmlFor="descending" className="text-muted-foreground">
              Descending
            </Label>
            <Switch id="descending" className="cursor-pointer" />
          </div>
        </div>
      </div>

      <div className="flex-grow overflow-y-auto rounded-md border bg-sidebar p-4">
        <div className="grid grid-cols-4 gap-4">
          {workItems.map((workItem) => (
            <WorkItem key={workItem.name} {...workItem} />
          ))}
        </div>
      </div>

      <div className="shrink-0 bg-background py-4">
        <div className="flex justify-end space-x-4">
          <Button variant="outline" className="cursor-pointer">
            <Printer />
            <span>Scan Prescriptions</span>
          </Button>
          <Button variant="outline" className="cursor-pointer">
            <FolderUp />
            <span>Load Inbound Prescriptions</span>
          </Button>
          <Button className="cursor-pointer">
            <FolderPlus />
            <span>Add Work</span>
          </Button>
        </div>
      </div>
    </div>
  );
}
