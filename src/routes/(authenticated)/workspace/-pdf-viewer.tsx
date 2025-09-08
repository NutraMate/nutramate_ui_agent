import { toast } from "sonner";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { Loader2, Pencil, Trash2 } from "lucide-react";
import { readBytes, writeBytes } from "@/api/file-system";
import { pdfDeletePages, pdfNumPages, pdfThumbnails } from "@/api/commands";
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerHeader,
  DrawerTitle,
  DrawerTrigger,
} from "@/components/ui/drawer";
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import { useWorkspace } from "./-context";

export default function PdfViewer() {
  const { prescription } = useWorkspace();

  const [pdf, setPdf] = useState<Uint8Array | null>(null);
  const [numPages, setNumPages] = useState(0);
  const [thumbnailUrls, setThumbnailUrls] = useState<string[]>([]);

  const [isEditingPdf, setIsEditingPdf] = useState(false);

  const [selectedIndexes, setSelectedIndexes] = useState<Set<number>>(
    new Set(),
  );

  const [src, setSrc] = useState<string | undefined>(undefined);

  async function updateThumbnails(pdf: Uint8Array) {
    if (thumbnailUrls.length > 0) {
      thumbnailUrls.forEach(URL.revokeObjectURL);
      setThumbnailUrls([]);
    }

    const newUrls = (await pdfThumbnails(pdf)).map((thumbnail) =>
      URL.createObjectURL(new Blob([thumbnail], { type: "image/jpeg" })),
    );

    setThumbnailUrls(newUrls);
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: Only re-execute when Image-Path changes
  useEffect(() => {
    if (prescription === null) {
      return;
    }

    setPdf(null);

    (async () => {
      const pdf = await readBytes(prescription["Image-Path"]);
      setPdf(pdf);
      setNumPages(await pdfNumPages(pdf));
    })();
  }, [prescription?.["Image-Path"]]);

  useEffect(() => {
    if (pdf === null) {
      setSrc(undefined);
      return;
    }

    const url = URL.createObjectURL(
      new Blob([pdf], {
        type: "application/pdf",
      }),
    );
    setSrc(`${url}#view=FitH`);

    return () => {
      URL.revokeObjectURL(url);
    };
  }, [pdf]);

  return (
    <div className="group relative h-full w-full overflow-hidden rounded">
      <iframe title="PDF Viewer" src={src} className="h-full w-full" />
      <Drawer
        open={isEditingPdf || undefined}
        onOpenChange={async (open) => {
          if (!pdf) {
            throw new Error("Cannot edit PDF when it is not loaded.");
          }

          if (open) {
            await updateThumbnails(pdf);
            return;
          }

          thumbnailUrls.forEach(URL.revokeObjectURL);
          setThumbnailUrls([]);
        }}
      >
        <DrawerTrigger asChild>
          <Button
            disabled={!pdf}
            variant="secondary"
            className="absolute right-4 bottom-2 rounded opacity-0 shadow transition-opacity duration-200 group-hover:opacity-100"
          >
            <Pencil />
            Edit
          </Button>
        </DrawerTrigger>
        <DrawerContent className="flex flex-col gap-2 p-2">
          <DrawerHeader>
            <DrawerTitle>Select Pages to Delete</DrawerTitle>
            {/* We still need to include description for accessibility purposes */}
            <DrawerDescription className="hidden">
              Select the pages you want to delete.
            </DrawerDescription>
          </DrawerHeader>
          <ScrollArea>
            <div className="flex gap-2 rounded-lg border p-4">
              {Array.from({ length: numPages }).map((_, i) => (
                <button
                  disabled={isEditingPdf}
                  type="button"
                  key={`thumbnail_${i + 1}`}
                  className={cn(
                    "flex aspect-[calc(8.5/11)] h-48 w-auto transform cursor-pointer items-center justify-center rounded-lg border-2 p-1 transition-all duration-200 hover:scale-105",
                    selectedIndexes.has(i) && "ring-2 ring-primary",
                  )}
                  onClick={() => {
                    if (isEditingPdf) {
                      return;
                    }

                    const newIndexes = new Set(selectedIndexes);
                    if (selectedIndexes.has(i)) {
                      newIndexes.delete(i);
                    } else {
                      newIndexes.add(i);
                    }
                    setSelectedIndexes(newIndexes);
                  }}
                >
                  {thumbnailUrls[i] ? (
                    <img
                      alt={`Page ${i + 1} Thumbnail`}
                      src={thumbnailUrls[i]}
                    />
                  ) : (
                    <Loader2 className="animate-spin" />
                  )}
                </button>
              ))}
            </div>

            <ScrollBar orientation="horizontal" />
          </ScrollArea>

          <Button
            disabled={isEditingPdf || selectedIndexes.size === 0}
            variant="destructive"
            onClick={async () => {
              if (pdf === null || prescription === null) {
                throw new Error("Cannot delete pages when pdf is null.");
              }

              setIsEditingPdf(true);

              try {
                const newPdf = await pdfDeletePages(
                  pdf,
                  Array.from(selectedIndexes),
                );

                await writeBytes(prescription["Image-Path"], newPdf);

                setSelectedIndexes(new Set());
                setNumPages((prev) => prev - selectedIndexes.size);
                setPdf(newPdf);
                await updateThumbnails(newPdf);
              } catch (e) {
                toast.error("Something went wrong while deleting pages");
                throw e;
              } finally {
                setIsEditingPdf(false);
              }
            }}
          >
            <Trash2 />
            Delete
          </Button>
        </DrawerContent>
      </Drawer>
    </div>
  );
}
