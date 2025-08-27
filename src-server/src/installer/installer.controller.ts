import { Controller, Get, Res, Param } from "@nestjs/common";
import { join } from "node:path";
import type { Response } from "express";

// biome-ignore lint/style/useImportType: It won't work if we only import its type
import { FileService } from "src/shared/file/file.service";

@Controller("installer")
export class InstallerController {
  private installersRoot = join(__dirname, "../../installers");

  constructor(private readonly fileService: FileService) {}

  @Get("/:filePath")
  async getFile(
    @Param("filePath") filePath: string,
    @Res({ passthrough: true }) res: Response,
  ) {
    return this.fileService.serveFile(this.installersRoot, filePath, res);
  }
}
