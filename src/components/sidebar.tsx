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

import { Moon, Sun, Menu, X, EllipsisVertical, LogOut } from "lucide-react";
import { useTheme } from "@/components/theme-provider";
import { useMemo, useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/store/authStore";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";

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
  const { isMobile } = useSidebar();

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
                      {user?.name?.charAt(0).toUpperCase()}
                    </AvatarFallback>
                  </Avatar>
                  <div className="grid flex-1 text-left text-sm leading-tight">
                    <span className="truncate font-medium">{user?.name}</span>
                    <span className="truncate text-muted-foreground text-xs">
                      {"user@example.com"}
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
                        {user?.name?.charAt(0).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                    <div className="grid flex-1 text-left text-sm leading-tight">
                      <span className="truncate font-medium">{user?.name}</span>
                      <span className="truncate text-muted-foreground text-xs">
                        {"user@example.com"}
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
