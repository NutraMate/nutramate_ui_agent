import type { ComponentProps } from "react";
import { Input as BaseInput } from "@/components/ui/input";
import { Skeleton as BaseSkeleton } from "@/components/ui/skeleton";
import { useWorkspace } from "./-context";
import { cn } from "@/lib/utils";
import BaseAutocompleteInput from "@/components/autocomplete-input";

export function Skeleton() {
  return <BaseSkeleton className="h-9 w-full" />;
}

interface InputProps extends ComponentProps<typeof BaseInput> {
  inputClassName?: string;
  label?: string;
}

export function Input({
  className,
  inputClassName,
  label,
  ...props
}: InputProps) {
  const { state } = useWorkspace();

  return (
    <div className={cn("flex w-full items-center gap-2", className)}>
      {label && <span className="text-nowrap">{label}</span>}
      {state.showSkeleton ? (
        <Skeleton />
      ) : (
        <BaseInput
          className={cn("!bg-background min-w-[100px]", inputClassName)}
          {...props}
        />
      )}
    </div>
  );
}

export function AutocompleteInput({
  className,
  ...props
}: ComponentProps<typeof BaseAutocompleteInput>) {
  const { state } = useWorkspace();

  if (state.showSkeleton) {
    return <Skeleton />;
  }

  return (
    <BaseAutocompleteInput
      className={cn("!bg-background min-w-[100px]", className)}
      {...props}
    />
  );
}
