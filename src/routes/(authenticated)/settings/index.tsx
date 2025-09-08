import { createFileRoute } from "@tanstack/react-router";
import type { ReactNode } from "react";
import SoftwareUpdate from "./-software-update";
import { Bot, History, Database, Printer, Settings2 } from "lucide-react";
import Workspace from "./-workspace";
import Scanner from "./-scanner";
import Agent from "./-agent";
import Data from "./-data";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface SettingsSearch {
  tabIndex?: number;
}

export const Route = createFileRoute("/(authenticated)/settings/")({
  component: Page,
  validateSearch: (search: SettingsSearch) => {
    return {
      tabIndex: search.tabIndex || 0,
    };
  },
});

interface SectionProps {
  title: string;
  description: string;
  children: ReactNode;
}

export function Section({ title, description, children }: SectionProps) {
  return (
    <section className="flex flex-col">
      <h3 className="text-nowrap font-medium text-xl">{title}</h3>
      <p className="mb-4 text-muted-foreground">{description}</p>
      <div className="flex flex-col gap-2">{children}</div>
    </section>
  );
}

export function SectionOption({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-center justify-between rounded-lg border p-2">
      {children}
    </div>
  );
}

const tabsContents = [
  {
    title: "Software Update",
    Icon: History,
    Component: SoftwareUpdate,
  },
  {
    title: "Workspace",
    Icon: Settings2,
    Component: Workspace,
  },
  {
    title: "Scanner",
    Icon: Printer,
    Component: Scanner,
  },
  {
    title: "Agent",
    Icon: Bot,
    Component: Agent,
  },
  {
    title: "Data",
    Icon: Database,
    Component: Data,
  },
];

function Page() {
  const { tabIndex } = Route.useSearch();

  return (
    <Tabs defaultValue={tabsContents[tabIndex].title}>
      <h1 className="font-bold text-3xl">Settings</h1>
      <div className="flex h-full w-3/4 gap-6">
        {tabsContents.map(({ title, Component }) => (
          <TabsContent
            key={title}
            value={title}
            className="rounded-lg border p-4"
          >
            <Component />
          </TabsContent>
        ))}
        <TabsList className="flex h-full flex-col border p-4">
          {tabsContents.map(({ title, Icon }) => (
            <TabsTrigger
              key={title}
              value={title}
              className="w-full cursor-pointer justify-start"
            >
              <Icon />
              {title}
            </TabsTrigger>
          ))}
        </TabsList>
      </div>
    </Tabs>
  );
}
