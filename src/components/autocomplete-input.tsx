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
import { type ComponentProps, useEffect, useMemo, useState } from "react";

export interface Choice {
  value: string;
  label: string;
}

interface AutocompleteInputProps extends ComponentProps<typeof BaseInput> {
  choices?: Choice[];
  onChoice?: (choice: Choice, index: number) => void;
  filter?: (choice: Choice) => boolean;
}

export default function AutocompleteInput({
  className,
  choices = [],
  onChoice,
  filter,
  value,
  onChange,
  onKeyDown,
  onClick,
  ...props
}: AutocompleteInputProps) {
  const [open, setOpen] = useState(false);
  const [inputValue, setInputValue] = useState(value?.toString() || "");

  useEffect(() => {
    setInputValue(value?.toString() || "");
  }, [value]);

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

  return (
    <Popover
      open={open}
      onOpenChange={(isOpen) => {
        if (!isOpen) setOpen(false);
      }}
    >
      <PopoverAnchor asChild>
        <BaseInput
          className={className}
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
                  setOpen(false);

                  onChoice?.(choice, i);
                }}
              >
                {choice.label}
              </CommandItem>
            ))}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
