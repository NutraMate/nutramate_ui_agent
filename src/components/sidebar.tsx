"use client";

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

import { Moon, Sun, Send, Menu, X } from "lucide-react";
import { useTheme } from "@/components/theme-provider";
import { useMemo, useState, useEffect } from "react";
import { Button } from "@/components/ui/button";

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

  return (
    <ShadcnSidebar collapsible="icon">
      <SidebarHeader>
        <img src={logo} alt="NutraMate Logo Icon" />
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Preferences</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem key="Change Theme">
              <SidebarMenuButton asChild>
                <button
                  type="button"
                  className="cursor-pointer"
                  onClick={toggleTheme}
                  onKeyDown={toggleTheme}
                >
                  <ThemeIcon />
                  <span>{themeLabel}</span>
                </button>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>

        <SidebarGroup>
          <SidebarGroupLabel>Help</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem key="Feedback">
              <SidebarMenuButton asChild>
                <div className="cursor-pointer">
                  <Send />
                  <span>Feedback</span>
                </div>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter />
    </ShadcnSidebar>
  );
}
