import { cn } from "@/lib/utils";
import { Upload } from "lucide-react";
import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { FileText } from "lucide-react";
import { ACCEPTED_PRESCRIPTION_IMAGE_FORMATS } from "@/utils/constants";

interface PrescriptionDropZoneProps {
  onDrop: (acceptedFiles: File[]) => void;
  accept?: string[];
  className?: string;
}

export default function PrescriptionDropZone({
  onDrop,
  accept = ACCEPTED_PRESCRIPTION_IMAGE_FORMATS,
  className,
}: PrescriptionDropZoneProps) {
  const handleDrop = useCallback(
    (acceptedFiles: File[]) => {
      onDrop(acceptedFiles);
    },
    [onDrop],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop: handleDrop,
  });

  return (
    <div
      {...getRootProps()}
      className={cn(
        "group relative flex h-full w-full cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-foreground/50 border-dashed p-8 text-center transition-colors duration-200 hover:border-primary hover:bg-primary/50",
        isDragActive && "border-primary bg-primary/50",
        className,
      )}
    >
      <input
        {...getInputProps()}
        className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
        accept={accept.join(", ")}
      />

      <div className="space-y-4">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-xl bg-foreground/80">
          <Upload className="h-8 w-8 text-background" />
        </div>

        <div className="space-y-2">
          <p className="font-bold text-2xl">
            {isDragActive
              ? "Drop your prescriptions here"
              : "Drag and drop your prescriptions here"}
          </p>
          {!isDragActive && (
            <p className="text-lg">
              or{" "}
              <span className="font-semibold text-primary">
                click to browse
              </span>{" "}
              from your computer
            </p>
          )}
        </div>

        <div className="flex items-center justify-center gap-2">
          <FileText className="size-5 text-foreground/80" />
          <span className="font-semibold text-foreground/80 text-sm">
            Supports:{" "}
            {accept
              .map((format) => format.toUpperCase().replace(".", ""))
              .join(", ")}
          </span>
        </div>
      </div>
    </div>
  );
}
