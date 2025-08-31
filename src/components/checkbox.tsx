import { Checkbox as ShadcnCheckbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { useId, type ComponentProps, type ReactNode } from "react";
import { cn } from "@/lib/utils";

interface CheckboxProps extends ComponentProps<typeof ShadcnCheckbox> {
  children: ReactNode;
  checkboxClassName?: string;
}

export default function Checkbox({
  children,
  className,
  checkboxClassName,
  ...props
}: CheckboxProps) {
  const id = useId();
  return (
    <Label
      id={id}
      className={cn(
        "flex cursor-pointer gap-2 text-nowrap rounded-md border border-ring p-2 shadow-xs transition-colors duration-200 hover:bg-accent/50 has-[:disabled]:cursor-not-allowed has-[[aria-checked=true]]:border-primary has-[[aria-checked=true]]:bg-primary/30 has-[:disabled]:opacity-50",
        className,
      )}
    >
      <ShadcnCheckbox
        id={id}
        className={cn("cursor-pointer", checkboxClassName)}
        {...props}
      />
      {children}
    </Label>
  );
}
