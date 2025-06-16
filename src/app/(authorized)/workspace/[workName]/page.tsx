"use client";

import FileDropZone from "@/components/file-drop-zone";
import { PRESCRIPTION_IMAGE_TYPES } from "@/utils/constants";

export default function Page() {
  return (
    <div>
      <FileDropZone onDrop={console.log} accept={PRESCRIPTION_IMAGE_TYPES} />
    </div>
  );
}
