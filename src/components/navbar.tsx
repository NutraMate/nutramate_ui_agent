import { SidebarTrigger } from "@/components/sidebar";
import { cn } from "@/lib/utils";
import logo from "@/assets/logo.webp";
import { Link } from "@tanstack/react-router";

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

      <div className="relative flex w-1/3 justify-center">
        <img src={logo} alt="NutraMate Logo" className="max-w-xs" />

        <Link
          to="/"
          className="absolute top-0 left-0 h-1/2 w-full transition duration-200 ease-in-out hover:scale-105"
        />
      </div>

      <div className="hidden w-1/3 justify-end lg:flex">
        <h3 className="text-nowrap text-right font-bold text-primary">
          Empowering pharmacies with AI
        </h3>
      </div>
    </nav>
  );
}
