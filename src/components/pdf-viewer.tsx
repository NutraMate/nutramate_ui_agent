import { useEffect, useRef, useState } from "react";
import { pdfjs, Document, Page } from "react-pdf";
import {
  Plus,
  Minus,
  RotateCw,
  Printer,
  ArrowLeft,
  ArrowRight,
} from "lucide-react";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "react-pdf/dist/Page/TextLayer.css";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  "pdfjs-dist/build/pdf.worker.min.mjs",
  import.meta.url,
).toString();

const SCALE_DELTA = 0.25;
const ROTATE_DELTA = 90;

const options = {
  cMapUrl: "/cmaps/",
  standardFontDataUrl: "/standard_fonts/",
  wasmUrl: "/wasm/",
};

interface PdfViewerProps {
  file: string | File | null;
}

export default function PdfViewer({ file }: PdfViewerProps) {
  const [currentPageIndex, setCurrentPageIndex] = useState(0);
  const [numPages, setNumPages] = useState(0);

  const [scale, setScale] = useState(1.0);
  const [rotate, setRotate] = useState(0);
  const [containerWidth, setContainerWidth] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        setContainerWidth(entry.contentRect.width);
      }
    });
    observer.observe(containerRef.current);

    return () => observer.disconnect();
  }, []);

  return (
    <Document
      inputRef={containerRef}
      className="relative"
      file={file}
      onLoadSuccess={({ numPages }) => setNumPages(numPages)}
      options={options}
      scale={scale}
      rotate={rotate}
    >
      <div className="sticky top-0 z-10 flex items-center border-b-1 bg-background px-10 py-1">
        <div className="flex gap-2">
          <Button
            variant="ghost"
            onClick={() => setScale((prev) => prev - SCALE_DELTA)}
          >
            <Minus />
            Zoom Out
          </Button>
          <Button
            variant="ghost"
            onClick={() => setScale((prev) => prev + SCALE_DELTA)}
          >
            <Plus />
            Zoom In
          </Button>
          <Button
            variant="ghost"
            onClick={() => setRotate((prev) => prev + ROTATE_DELTA)}
          >
            <RotateCw />
            Rotate
          </Button>
        </div>

        <div className="-translate-x-1/2 absolute left-1/2 flex items-center gap-2">
          <Button
            variant="ghost"
            disabled={currentPageIndex === 0}
            onClick={() => setCurrentPageIndex((prev) => Math.max(0, prev - 1))}
          >
            <ArrowLeft />
            Previous
          </Button>
          <Input
            type="number"
            min={1}
            max={numPages}
            value={currentPageIndex + 1}
            onInput={(e) => {
              const value = Math.floor(e.currentTarget.valueAsNumber || 1);
              setCurrentPageIndex(
                Math.min(Math.max(value - 1, 0), numPages - 1),
              );
            }}
          />
          <span className="text-nowrap">of {numPages}</span>
          <Button
            variant="ghost"
            disabled={currentPageIndex === numPages - 1}
            onClick={() =>
              setCurrentPageIndex((prev) => Math.min(prev + 1, numPages - 1))
            }
          >
            Next
            <ArrowRight />
          </Button>
        </div>

        <div className="ml-auto flex">
          <Button variant="ghost">
            <Printer />
            Print
          </Button>
        </div>
      </div>
      <Page pageIndex={currentPageIndex} width={containerWidth} />
    </Document>
  );
}
