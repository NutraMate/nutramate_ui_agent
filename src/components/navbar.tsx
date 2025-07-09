import { Link } from "@tanstack/react-router";
import { SidebarTrigger } from "@/components/sidebar";
import { cn } from "@/lib/utils";
import logo from "@/assets/logo.webp";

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

      <Link to="/" className="flex w-1/3 justify-center">
        <img
          src={logo}
          alt="NutraMate Logo"
          className="max-w-xs transition duration-200 ease-in-out hover:scale-105"
        />
      </Link>

      <div className="hidden w-1/3 justify-end lg:flex">
        <h3 className="text-nowrap text-right font-bold text-primary">
          Empowering pharmacies with AI
        </h3>
      </div>
    </nav>
  );
}
