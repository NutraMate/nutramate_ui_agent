import {
  Card,
  CardAction,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ExternalLink, Archive, Trash2 } from "lucide-react";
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

interface WorkItemProps {
  name: string;
  numDocuments: number;
  lastUpdatedAt: string;
}

function WorkItem({ name, numDocuments, lastUpdatedAt }: WorkItemProps) {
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
        <p>
          <span className="font-bold">Number of Documents: </span>
          {numDocuments}
        </p>
        <p>
          <span className="font-bold">Last Updated At: </span>
          {lastUpdatedAt}
        </p>
      </CardContent>
      <CardFooter className="flex justify-end gap-3">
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
    lastUpdatedAt: "2021-01-01",
  }));

  return (
    <div className="flex h-full flex-col">
      <div className="shrink-0 bg-background py-4">
        <div className="flex space-x-4">
          <Input placeholder="Search" />
          <Select>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Sort By" />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                <SelectItem value="1">Name</SelectItem>
                <SelectItem value="2">Number of Documents</SelectItem>
                <SelectItem value="3">Time Updated</SelectItem>
              </SelectGroup>
            </SelectContent>
          </Select>
          <div className="flex items-center space-x-2">
            <Switch id="descending" />
            <Label htmlFor="descending">Descending</Label>
          </div>
        </div>
      </div>

      <div className="flex-grow overflow-y-auto rounded-md border bg-muted p-4">
        <div className="grid grid-cols-4 gap-4">
          {workItems.map((workItem) => (
            <WorkItem key={workItem.name} {...workItem} />
          ))}
        </div>
      </div>

      <div className="shrink-0 bg-background py-4">
        <div className="flex justify-end space-x-4">
          <Button variant="outline">Scan Prescriptions</Button>
          <Button variant="outline">Load Inbound Prescriptions</Button>
          <Button>Add Work</Button>
        </div>
      </div>
    </div>
  );
}
