import { Logo } from "@/images";
import Link from "next/link";
import { SidebarTrigger } from "@/components/sidebar";
import { cn } from "@/lib/utils";

interface NavbarProps {
  className?: string;
}

export default function Navbar({ className }: NavbarProps) {
  return (
    <nav
      className={cn("sticky top-0 flex items-center bg-background", className)}
    >
      <div className="w-1/3">
        <SidebarTrigger />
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
  );
}
