import { twMerge } from "tailwind-merge";
import { clsx, type ClassValue } from "clsx";

/**
 * Merge Tailwind CSS classes
 * @param classes The classes to merge
 */
export function cn(...classes: ClassValue[]): string {
  return twMerge(clsx(...classes));
}
