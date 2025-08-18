import {
  Sidebar as ShadcnSidebar,
  SidebarContent,
  SidebarGroup,
  SidebarFooter,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarHeader,
  useSidebar,
} from "@/components/ui/sidebar";
import logo from "@/assets/logo-icon.webp";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

import {
  Moon,
  Sun,
  Menu,
  X,
  EllipsisVertical,
  LogOut,
  Send,
  SendHorizonal,
  Settings2,
  House,
} from "lucide-react";
import { useTheme } from "@/components/theme-provider";
import { useMemo, useState, useEffect, useId } from "react";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/stores/auth-store";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";
import { Popover, PopoverContent, PopoverTrigger } from "./ui/popover";
import { Input } from "./ui/input";
import { Textarea } from "./ui/textarea";
import { Label } from "./ui/label";
import { usePrescriptionStore } from "@/stores/prescription-store";
import { send as sendEmail } from "@/api/email";
import { info } from "@tauri-apps/plugin-log";
import { toast } from "sonner";
import { VITE_FEEDBACK_EMAIL_ADDRESS } from "@/utils/env";
import { Separator } from "./ui/separator";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "./ui/select";
import {
  AdjudicationDecisionSchema,
  MedicineStatusSchema,
} from "@/api/storage";
import { useSettingsStore } from "@/stores/settings-store";
import { Checkbox } from "./ui/checkbox";
import { RadioGroup, RadioGroupItem } from "./ui/radio-group";
import { Switch } from "./ui/switch";
import { Link } from "@tanstack/react-router";

export function SidebarTrigger() {
  const { toggleSidebar, open } = useSidebar();

  const Icon = useMemo(() => (open ? X : Menu), [open]);

  return (
    <Button
      variant="ghost"
      className="cursor-pointer has-[>svg]:p-0"
      onClick={toggleSidebar}
    >
      <Icon className="size-8" />
    </Button>
  );
}

export default function Sidebar() {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const { workName, prescriptionName } = usePrescriptionStore();
  const { isMobile } = useSidebar();
  const {
    oldAdjudication,
    updateOldAdjudication,
    defaultValues,
    updateDefaultValues,
  } = useSettingsStore();

  const fillLaterId = useId();
  const fillNowId = useId();
  const workNameId = useId();
  const prescriptionNameId = useId();
  const feedbackMessageId = useId();

  const [feedbackWorkName, setFeedbackWorkName] = useState("");
  const [feedbackPrescriptionName, setFeedbackPrescriptionName] = useState("");
  const [feedbackMessage, setFeedbackMessage] = useState("");
  const [sendingFeedback, setSendingFeedback] = useState(false);

  useEffect(() => {
    if (workName === null || prescriptionName === null) {
      return;
    }

    setFeedbackWorkName(workName);
    setFeedbackPrescriptionName(prescriptionName);
  }, [workName, prescriptionName]);

  const [isMounted, setIsMounted] = useState(false);
  const { theme, setTheme } = useTheme();

  const ThemeIcon = useMemo(() => {
    return theme === "dark" ? Sun : Moon;
  }, [theme]);

  const themeLabel = useMemo(() => {
    return theme === "dark" ? "Switch to light theme" : "Switch to dark theme";
  }, [theme]);

  function toggleTheme() {
    setTheme(theme === "dark" ? "light" : "dark");
  }

  useEffect(() => {
    setIsMounted(true);
  }, []);

  if (!isMounted) {
    return null;
  }

  async function sendFeedBack() {
    if (!feedbackMessage.trim()) {
      return;
    }

    setSendingFeedback(true);

    info("Sending feedback...");
    const promise = sendEmail({
      to: VITE_FEEDBACK_EMAIL_ADDRESS,
      subject: `Feedback from Pharmacy '${user?.name} (${user?.accountId})'`,
      message: `Work Name: ${feedbackWorkName}\n\nPrescription Name: ${feedbackPrescriptionName}\n\nMessage:\n${feedbackMessage}`,
    });

    toast.promise(promise, {
      loading: "Sending feedback...",
      success: "Feedback sent successfully.",
      error:
        "Something went wrong while sending feedback. Please try again later.",
    });

    try {
      await promise;

      setFeedbackMessage("");
    } finally {
      setSendingFeedback(false);
    }
  }

  return (
    <ShadcnSidebar collapsible="icon">
      <SidebarHeader>
        <img src={logo} alt="NutraMate Logo Icon" />
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Navigation</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem key="Home">
              <SidebarMenuButton asChild>
                <Link to="/">
                  <House />
                  Home
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>

        <SidebarGroup>
          <SidebarGroupLabel>Settings</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem key="Change Theme">
              <SidebarMenuButton
                className="cursor-pointer"
                onClick={toggleTheme}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    toggleTheme();
                  }
                }}
              >
                <ThemeIcon />
                <span>{themeLabel}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem key="Default Options">
              <Popover>
                <PopoverTrigger asChild>
                  <SidebarMenuButton className="cursor-pointer">
                    <Settings2 />
                    Preferences
                  </SidebarMenuButton>
                </PopoverTrigger>
                <PopoverContent className="flex w-full flex-col gap-4">
                  <div>
                    <span>Configurations</span>
                    <Separator />
                  </div>

                  <div className="mb-2 flex items-center gap-2">
                    <span className="text-nowrap">Old Adjudication</span>
                    <Switch
                      checked={oldAdjudication}
                      onCheckedChange={(value) => updateOldAdjudication(value)}
                    />
                  </div>

                  <div>
                    <span>Default Values</span>
                    <Separator />
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-nowrap">Delete Inbound</span>
                    <Checkbox
                      checked={defaultValues.deleteInbound}
                      onCheckedChange={(value) =>
                        updateDefaultValues({ deleteInbound: !!value })
                      }
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-nowrap">Rx Status</span>
                    <Select
                      value={defaultValues.medicineStatus}
                      onValueChange={(value) =>
                        updateDefaultValues({
                          medicineStatus: MedicineStatusSchema.parse(value),
                        })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Rx Status" />
                      </SelectTrigger>
                      <SelectContent>
                        {MedicineStatusSchema.options.map((option) => (
                          <SelectItem key={option} value={option}>
                            {option}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  {oldAdjudication && (
                    <RadioGroup
                      className="flex gap-8"
                      value={defaultValues.adjudicationDecision}
                      onValueChange={(value) =>
                        updateDefaultValues({
                          adjudicationDecision:
                            AdjudicationDecisionSchema.parse(value),
                        })
                      }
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
                  )}
                </PopoverContent>
              </Popover>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>
        <SidebarGroup>
          <SidebarGroupLabel>Supports</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem key="Send Feedback">
              <Popover>
                <PopoverTrigger asChild>
                  <SidebarMenuButton className="cursor-pointer">
                    <Send />
                    Send Feedback
                  </SidebarMenuButton>
                </PopoverTrigger>
                <PopoverContent className="flex flex-col gap-4">
                  {workName && (
                    <div className="flex flex-col gap-2">
                      <Label htmlFor={workNameId}>Work Name</Label>
                      <Input
                        id={workNameId}
                        disabled={sendingFeedback}
                        value={feedbackWorkName}
                        onChange={(e) => setFeedbackWorkName(e.target.value)}
                        placeholder="Work Name"
                      />
                    </div>
                  )}

                  {prescriptionName && (
                    <div className="flex flex-col gap-2">
                      <Label htmlFor={prescriptionNameId}>
                        Prescription Name
                      </Label>
                      <Input
                        id={prescriptionNameId}
                        disabled={sendingFeedback}
                        value={feedbackPrescriptionName}
                        onChange={(e) =>
                          setFeedbackPrescriptionName(e.target.value)
                        }
                        placeholder="Prescription Name"
                      />
                    </div>
                  )}

                  <div className="flex flex-col gap-2">
                    <Label htmlFor={feedbackMessageId}>Message</Label>
                    <Textarea
                      id={feedbackMessageId}
                      disabled={sendingFeedback}
                      value={feedbackMessage}
                      required
                      onChange={(e) => setFeedbackMessage(e.target.value)}
                      placeholder="Message"
                    />
                  </div>

                  <Button
                    disabled={!feedbackMessage.trim() || sendingFeedback}
                    onClick={sendFeedBack}
                  >
                    Send
                    <SendHorizonal />
                  </Button>
                </PopoverContent>
              </Popover>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter>
        <SidebarMenu>
          <SidebarMenuItem>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <SidebarMenuButton
                  size="lg"
                  className="cursor-pointer data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground"
                >
                  <Avatar className="h-8 w-8 rounded-lg grayscale">
                    <AvatarImage src={"https://example.com"} alt={user?.name} />
                    <AvatarFallback className="rounded-lg">
                      {user?.name?.charAt(0).toUpperCase() || "N"}
                    </AvatarFallback>
                  </Avatar>
                  <div className="grid flex-1 text-left text-sm leading-tight">
                    <span className="truncate font-medium">
                      {user?.name || "No Name"}
                    </span>
                    <span className="truncate text-muted-foreground text-xs">
                      {user?.email}
                    </span>
                  </div>
                  <EllipsisVertical className="ml-auto size-4" />
                </SidebarMenuButton>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                className="w-(--radix-dropdown-menu-trigger-width) min-w-56 rounded-lg"
                side={isMobile ? "bottom" : "right"}
                align="end"
                sideOffset={4}
              >
                <DropdownMenuLabel className="p-0 font-normal">
                  <div className="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
                    <Avatar className="h-8 w-8 rounded-lg">
                      <AvatarImage
                        src={"https://example.com"}
                        alt={user?.name}
                      />
                      <AvatarFallback className="rounded-lg">
                        {user?.name?.charAt(0).toUpperCase() || "N"}
                      </AvatarFallback>
                    </Avatar>
                    <div className="grid flex-1 text-left text-sm leading-tight">
                      <span className="truncate font-medium">
                        {user?.name || "No Name"}
                      </span>
                      <span className="truncate text-muted-foreground text-xs">
                        {user?.email}
                      </span>
                    </div>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={logout}>
                  <LogOut />
                  Log out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </ShadcnSidebar>
  );
}
