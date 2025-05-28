import { Icon } from "@iconify/react";
import { Logo } from "@/images";
import Link from "next/link";

export default function Navbar() {
  return (
    <nav className="flex items-center">
      <div className="flex w-1/3 justify-start">
        <Icon icon="material-symbols:menu-rounded" width={32} />
      </div>

      <Link href="/" className="flex w-1/3 justify-center">
        <Logo className="max-w-xs" />
      </Link>

      <div className="flex w-1/3 justify-end">
        <h3 className="text-right font-bold">Empowering pharmacies with AI</h3>
      </div>
    </nav>
  );
}
