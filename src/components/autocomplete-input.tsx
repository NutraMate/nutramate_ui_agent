import BaseInput from "@/components/input";
import {
  Command,
  CommandEmpty,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import {
  Popover,
  PopoverContent,
  PopoverAnchor,
} from "@/components/ui/popover";
import { cn } from "@/lib/utils";
import { type ComponentProps, useEffect, useMemo, useState } from "react";

export interface Choice {
  value: string;
  label: string;
  similarity: number;
}

interface AutocompleteInputProps extends ComponentProps<typeof BaseInput> {
  choices?: Choice[];
  onChoice?: (choice: Choice, index: number) => void;
  filter?: (choice: Choice) => boolean;
  similarity?: number;
}

export default function AutocompleteInput({
  className,
  choices = [],
  onChoice,
  filter,
  value,
  similarity,
  onChange,
  onKeyDown,
  onClick,
  ...props
}: AutocompleteInputProps) {
  const [open, setOpen] = useState(false);
  const [inputValue, setInputValue] = useState(value?.toString() || "");
  const [similarityValue, setSimilarityValue] = useState(similarity);

  useEffect(() => setInputValue(value?.toString() || ""), [value]);

  useEffect(() => setSimilarityValue(similarity), [similarity]);

  const filtered = useMemo(() => {
    const query = inputValue.toLowerCase().trim();
    if (!query) {
      return choices;
    }

    return choices.filter((choice) => {
      if (filter) {
        return filter(choice);
      }
      return choice.value.toLowerCase().includes(query);
    });
  }, [inputValue, choices, filter]);

  const similarityBgColor = useMemo(() => {
    if (similarityValue !== undefined) {
      if (similarityValue >= 0.8) {
        return "bg-green-300 dark:bg-green-700";
      } else if (similarityValue >= 0.6) {
        return "bg-yellow-300 dark:bg-yellow-800";
      }
    }
    return "bg-red-300 dark:bg-red-800";
  }, [similarityValue]);

  return (
    <Popover
      open={open}
      onOpenChange={(isOpen) => {
        if (!isOpen) setOpen(false);
      }}
    >
      <PopoverAnchor asChild>
        <div className="flex">
          <BaseInput
            className={cn(
              className,
              similarityValue !== undefined && "rounded-r-none border-r-0",
            )}
            value={inputValue}
            onClick={(e) => {
              onClick?.(e);
              if (open) {
                return;
              }
              setOpen(true);
            }}
            onChange={(e) => {
              setInputValue(e.target.value);
              setOpen(true);

              onChange?.(e);
            }}
            onKeyDown={(e) => {
              if (e.key === "Escape" || e.key === "Enter") {
                setOpen(false);
              }

              onKeyDown?.(e);
            }}
            {...props}
          />
          {similarityValue !== undefined && (
            <div
              className={cn(
                "flex h-9 items-center justify-center rounded-r-md border border-input border-l-0 p-2 shadow-xs transition-[color,box-shadow]",
                similarityBgColor,
              )}
            >
              {Math.floor(similarityValue * 100)}%
            </div>
          )}
        </div>
      </PopoverAnchor>

      <PopoverContent
        align="start"
        className="w-[--radix-popper-anchor-width] p-0"
        onOpenAutoFocus={(e) => e.preventDefault()} // prevent popover stealing focus
      >
        <Command>
          <CommandList>
            <CommandEmpty className="p-2 text-sm">No Results.</CommandEmpty>
            {filtered.map((choice, i) => (
              <CommandItem
                key={`${choice.value}_${i}`}
                value={`${choice.value}_${i}`} // append index to avoid duplicate values
                onSelect={() => {
                  setInputValue(choice.value.replace(/_\d+$/, ""));
                  if (similarity !== undefined) {
                    setSimilarityValue(choice.similarity);
                  }
                  setOpen(false);

                  onChoice?.(choice, i);
                }}
              >
                {similarityValue === undefined
                  ? choice.label
                  : `${choice.label} (${Math.floor(similarityValue * 100)}%)`}
              </CommandItem>
            ))}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
