"use client";

import { type ComponentProps, useState, useEffect, useRef } from "react";
import { Input as ShadcnInput } from "@/components/ui/input";
import { AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";

interface ErrorInput extends ComponentProps<typeof ShadcnInput> {
  error?: string;
  preserveErrorSpace?: boolean;
}

export default function ErrorInput({
  error,
  preserveErrorSpace,
  required,
  value,
  onChange,
  onBlur,
  className,
  ...props
}: ErrorInput) {
  const [inputValue, setInputValue] = useState<typeof value>(value);
  const [errorText, setErrorText] = useState<string | undefined>(error);
  const [prevErrorText, setPrevErrorText] = useState<string | undefined>(
    undefined,
  );

  // Sync local value with external value prop
  useEffect(() => {
    setInputValue(value);
  }, [value]);

  useEffect(() => {
    if (required && !inputValue) {
      setErrorText("This field is required.");
      return;
    }
    setErrorText(error);
  }, [error, required, inputValue]);

  // Store previous error for animation fallback
  useEffect(() => {
    if (errorText) {
      setPrevErrorText(errorText);
    }
  }, [errorText]);

  return (
    <div className="w-full">
      <div className="relative">
        <ShadcnInput
          value={inputValue}
          className={cn(
            "transition-colors duration-200",
            errorText && "border-destructive focus-visible:ring-destructive",
            className,
          )}
          required={required}
          onChange={(e) => {
            setInputValue(e.target.value);
            onChange?.(e);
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
          {errorText || prevErrorText}
        </div>
      </div>
    </div>
  );
}
