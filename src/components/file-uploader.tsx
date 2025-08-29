import { cn } from "@/lib/utils";
import { Upload } from "lucide-react";
import { useCallback } from "react";
import { type DropzoneOptions, useDropzone } from "react-dropzone";
import { FileText } from "lucide-react";

interface FileUploaderProps extends Omit<DropzoneOptions, "accept"> {
  onFiles: (files: File[]) => void;
  accept?: string[];
  className?: string;
}

export default function FileUploader({
  onFiles,
  accept = [],
  className,
}: FileUploaderProps) {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => onFiles(acceptedFiles),
    [onFiles],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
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
              ? "Drop your files here"
              : "Drag and drop your files here"}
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

        {accept.length > 0 && (
          <div className="flex items-center justify-center gap-2">
            <FileText className="size-5 text-foreground/80" />
            <span className="font-semibold text-foreground/80 text-sm">
              Supports:{" "}
              {accept
                .map((format) => format.toUpperCase().replace(".", ""))
                .join(", ")}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
