import { SidebarTrigger } from "@/components/sidebar";
import { cn } from "@/lib/utils";
import logo from "@/assets/logo.webp";

interface NavbarProps {
  className?: string;
}

export default function Navbar({ className }: NavbarProps) {
  return (
    <nav
      className={cn(
        "sticky top-0 flex items-center justify-between bg-background",
        className,
      )}
    >
      <div className="w-1/3">
        <SidebarTrigger />
      </div>

      <img
        src={logo}
        alt="NutraMate Logo"
        className="max-w-xs justify-center"
      />

      <div className="hidden w-1/3 justify-end lg:flex">
        <h3 className="text-nowrap text-right font-bold text-primary">
          Empowering pharmacies with AI
        </h3>
      </div>
    </nav>
  );
}
