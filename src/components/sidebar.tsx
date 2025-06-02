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
} from "@/components/ui/sidebar";
import { LogoIcon } from "@/images";

import { Moon, Sun, Send } from "lucide-react";
import { useTheme } from "next-themes";
import { useMemo, useState, useEffect } from "react";

export default function Sidebar() {
  const [ isMounted, setIsMounted ] = useState(false);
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
  }, [setIsMounted]);

  if (!isMounted) {
    return null;
  }

  return (
    <ShadcnSidebar collapsible="icon">
      <SidebarHeader>
          <LogoIcon />
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Preferences</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem key="Change Theme">
              <SidebarMenuButton asChild>
                <div
                  className="cursor-pointer"
                  onClick={toggleTheme}
                  onKeyDown={toggleTheme}
                >
                  <ThemeIcon />
                  <span>{themeLabel}</span>
                </div>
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
