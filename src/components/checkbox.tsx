import { Checkbox as ShadcnCheckbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { useId, type ComponentProps, type ReactNode } from "react";
import { cn } from "@/lib/utils";

interface CheckboxProps extends ComponentProps<typeof ShadcnCheckbox> {
  children: ReactNode;
}

export default function Checkbox({
  children,
  className,
  ...props
}: CheckboxProps) {
  const id = useId();
  return (
    <Label className="flex items-start gap-3 rounded-lg border p-3 hover:bg-accent/50 has-[[aria-checked=true]]:border-primary has-[[aria-checked=true]]:bg-blue-50 dark:has-[[aria-checked=true]]:border-blue-900 dark:has-[[aria-checked=true]]:bg-blue-950">
      <ShadcnCheckbox
        id={id}
        className={cn(
          "data-[state=checked]:border-primary data-[state=checked]:bg-primary data-[state=checked]:text-white dark:data-[state=checked]:border-blue-700 dark:data-[state=checked]:bg-blue-700",
          className,
        )}
        {...props}
      />
      <div className="grid gap-1.5 font-normal">
        <p className="font-medium text-sm leading-none">Enable notifications</p>
        <p className="text-muted-foreground text-sm">
          You can enable or disable notifications at any time.
        </p>
      </div>
    </Label>
  );
}
