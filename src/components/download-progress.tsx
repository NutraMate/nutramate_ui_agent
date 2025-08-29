import { Progress as ShadcnProgress } from "@/components/ui/progress";
import type { ComponentProps } from "react";

interface ProgressProps extends ComponentProps<typeof ShadcnProgress> {
  progress: number;
  total: number;
}

export default function DownloadProgress({
  className,
  progress,
  total,
}: ProgressProps) {
  return (
    <div className="flex flex-col">
      <ShadcnProgress value={(progress / total) * 100} className={className} />
      <p className="mt-1 text-muted-foreground text-sm">
        {Math.floor((progress / total) * 100)}% -{" "}
        {(progress / 1024 / 1024).toFixed(1)} MB /{" "}
        {(total / 1024 / 1024).toFixed(1)} MB
      </p>
    </div>
  );
}
