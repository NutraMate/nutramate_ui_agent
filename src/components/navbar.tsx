"use client";

import { Logo } from "@/images";
import Link from "next/link";
import { useSidebar } from "@/components/ui/sidebar";
import { Menu, X } from "lucide-react";
import Sidebar from "@/components/sidebar";
import { useMemo } from "react";

interface NavbarProps {
  children: React.ReactNode;
}

export default function Navbar({ children }: NavbarProps) {
  const { toggleSidebar, open } = useSidebar();

  const Icon = useMemo(() => (open ? X : Menu), [open]);

  return (
    <>
      <Sidebar />

      <div className="flex h-[calc(100vh-64px)] w-full flex-col bg-background px-5">
        <nav className="sticky top-0 flex h-[64px] items-center bg-background">
          <div className="w-1/3">
            <Icon
              className="cursor-pointer hover:scale-110"
              size={32}
              onClick={toggleSidebar}
            />
          </div>

          <Link href="/" className="flex w-1/3 justify-center">
            <Logo className="max-w-xs transition duration-200 ease-in-out hover:scale-105" />
          </Link>

          <div className="flex w-1/3 justify-end">
            <h3 className="text-right font-bold text-primary">
              Empowering pharmacies with AI
            </h3>
          </div>
        </nav>
        {children}
      </div>
    </>
  );
}
