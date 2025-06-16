import { cn } from "@/lib/utils";
import { Upload } from "lucide-react";
import { useCallback } from "react";
import { useDropzone } from "react-dropzone";

interface FileDropZoneProps {
  onDrop: (acceptedFiles: File[]) => void;
  accept: string[];
  className?: string;
}

export default function FileDropZone({
  onDrop,
  accept,
  className,
}: FileDropZoneProps) {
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
        "relative cursor-pointer rounded-lg border-2 border-dashed p-8 text-center transition-all duration-200",
        isDragActive
          ? "border-primary bg-primary-50"
          : "border-gray-300 hover:border-gray-400 hover:bg-gray-50",
        className,
      )}
    >
      <input
        {...getInputProps()}
        className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
        accept={accept.join(", ")}
      />

      <div className="space-y-4">
        <div
          className={
            "mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-gray-100 transition-colors"
          }
        >
          <Upload
            className={cn(
              "h-8 w-8",
              isDragActive ? "text-primary" : "text-gray-600",
            )}
          />
        </div>

        <div>
          <p
            className={cn(
              "font-medium text-lg",
              isDragActive ? "text-primary-600" : "text-gray-700",
            )}
          >
            {isDragActive
              ? "Drop files here"
              : "Drop files here, or click to browse"}
          </p>
          <p className="mt-1 text-gray-500 text-sm">
            Accepted formats:{" "}
            {accept.map((format) => format.replace(".", "")).join(", ")}
          </p>
        </div>
      </div>
    </div>
  );
}
