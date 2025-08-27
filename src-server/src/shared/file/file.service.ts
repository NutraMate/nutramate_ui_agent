import { Injectable, NotFoundException, StreamableFile } from "@nestjs/common";
import { createReadStream } from "node:fs";
import { access, constants, stat } from "node:fs/promises";
import { resolve, sep } from "node:path";
import type { Response } from "express";

@Injectable()
export class FileService {
  async serveFile(
    root: string,
    filePath: string,
    res: Response,
  ): Promise<StreamableFile> {
    const fullPath = resolve(root, filePath);
    if (!fullPath.startsWith(root + sep)) {
      throw new NotFoundException(`File not found: ${filePath}`);
    }

    try {
      await access(fullPath, constants.F_OK);
    } catch {
      throw new NotFoundException(`File not found: ${filePath}`);
    }

    const stats = await stat(fullPath);
    res.setHeader("Content-Length", stats.size);
    res.setHeader("Content-Type", "application/octet-stream");

    return new StreamableFile(createReadStream(fullPath));
  }
}
