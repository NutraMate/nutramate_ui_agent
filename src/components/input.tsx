"use client";

import { type ComponentProps, useState, useMemo, useEffect } from "react";
import { Input as ShadcnInput } from "@/components/ui/input";
import { AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";

interface InputProps extends ComponentProps<typeof ShadcnInput> {
  error?: string;
  preserveErrorSpace?: boolean;
}

export default function Input({
  error,
  preserveErrorSpace,
  required,
  onChange,
  onBlur,
  className,
  ...props
}: InputProps) {
  const [errorText, setErrorText] = useState(error);
  const [prevErrorText, setPrevErrorText] = useState(error);

  function setRequiredErrorText(target: HTMLInputElement) {
    if (!required || error || target.value.trim() !== "") {
      setErrorText(error);
      return;
    }

    setErrorText("This field is required.");
  }

  useEffect(() => {
    setErrorText(error);
  }, [error]);

  useEffect(() => {
    if (errorText) {
      setPrevErrorText(errorText);
    }
  }, [errorText]);

  return (
    <div className="w-full">
      <div className="relative">
        <ShadcnInput
          className={cn(
            "transition-colors duration-200",
            errorText && "border-destructive focus-visible:ring-destructive",
            className,
          )}
          required={required}
          onChange={(e) => {
            setRequiredErrorText(e.target);
            onChange?.(e);
          }}
          onBlur={(e) => {
            setRequiredErrorText(e.target);
            onBlur?.(e);
          }}
          {...props}
        />
        {errorText && (
          <AlertCircle className="-translate-y-1/2 absolute top-1/2 right-3 h-4 w-4 text-destructive" />
        )}
      </div>

      <div
        className={cn(
          "overflow-hidden transition-all duration-300 ease-in-out",
          errorText
            ? "mt-1 max-h-10 translate-y-0 opacity-100"
            : "-translate-y-2 mt-0 max-h-0 opacity-0",
          preserveErrorSpace && "mt-1 max-h-10",
        )}
      >
        <div className="flex transform items-center gap-1 text-destructive text-sm">
          <AlertCircle className="h-3 w-3" />
          {/* We need prevErrorText so that the text doesn't disappear while showing the animation */}
          {errorText || prevErrorText}
        </div>
      </div>
    </div>
  );
}
