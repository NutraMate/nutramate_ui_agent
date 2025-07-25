import {
  Controller,
  Get,
} from "@nestjs/common";
import { readFile } from "node:fs/promises";
import { join, resolve } from "node:path";

@Controller("license")
export class LicenseController {

  private licensesRoot = join(__dirname, "../../licenses");
  
  @Get("/web-twain")
  async getWebTwainLicenseKey() {
    const fullPath = resolve(this.licensesRoot, "web-twain.lic");
    return await readFile(fullPath, "utf-8");
  }
}
