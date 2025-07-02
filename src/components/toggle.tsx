import { cn } from "@/lib/utils";
import { Button } from "./ui/button";
import type { ButtonHTMLAttributes } from "react";

interface ToggleProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "type"> {
  className?: string;
  checked?: boolean;
  type?: "checkbox" | "radio";
}

export default function Toggle({
  className,
  checked = false,
  type = "checkbox",
  children,
  ...props
}: ToggleProps) {
  return (
    <Button
      variant="outline"
      className={cn(
        "flex items-center gap-2 rounded-md border border-input p-2",
        checked && "!border-primary",
        className,
      )}
      {...props}
    >
      {children}
      <div
        className={cn(
          "h-2 w-2 flex-shrink-0 bg-input",
          checked && "bg-primary",
          type === "radio" ? "rounded-full" : "rounded-xs",
        )}
      />
    </Button>
  );
}
