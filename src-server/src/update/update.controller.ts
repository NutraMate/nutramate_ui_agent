import {
  Controller,
  Get,
  NotFoundException,
  Param,
  StreamableFile,
} from "@nestjs/common";
import { createReadStream } from "node:fs";
import { access, constants } from "node:fs/promises";
import { join, resolve, sep } from "node:path";

@Controller("update")
export class UpdateController {
  private updatesRoot = join(__dirname, "../../updates");

  @Get("/:filePath")
  async getFile(@Param("filePath") filePath: string) {
    const fullPath = resolve(this.updatesRoot, filePath);

    // Prevent path traversal attacks
    if (!fullPath.startsWith(this.updatesRoot + sep)) {
      throw new NotFoundException(`File not found: ${filePath}`);
    }

    try {
      await access(fullPath, constants.F_OK);
    } catch {
      throw new NotFoundException(`File not found: ${filePath}`);
    }

    const fileStream = createReadStream(fullPath);
    return new StreamableFile(fileStream);
  }
}
