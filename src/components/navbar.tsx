"use client";

import { Logo } from "@/images";
import Link from "next/link";
import {
  Sidebar,
  SidebarHeader,
  SidebarContent,
  SidebarGroup,
  SidebarFooter,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar";
import { Icon } from "@iconify/react";

interface NavbarProps {
  children: React.ReactNode;
}

export default function Navbar({ children }: NavbarProps) {
  const { toggleSidebar } = useSidebar();

  return (
    <>
      <Sidebar>
        <SidebarHeader />
        <SidebarContent>
          <SidebarGroup />
          <SidebarGroup />
        </SidebarContent>
        <SidebarFooter />
      </Sidebar>

      <div className="w-full px-5">
        <nav className="flex items-center">
          <div className="w-1/3">
            <Icon
              icon="material-symbols:menu-rounded"
              onClick={toggleSidebar}
              width={32}
            />
          </div>

          <Link href="/" className="flex w-1/3 justify-center">
            <Logo className="max-w-xs" />
          </Link>

          <div className="flex w-1/3 justify-end">
            <h3 className="text-right font-bold">
              Empowering pharmacies with AI
            </h3>
          </div>
        </nav>
        {children}
      </div>
    </>
  );
}
