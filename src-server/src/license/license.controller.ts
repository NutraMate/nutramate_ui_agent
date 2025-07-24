import {
  Controller,
  Get,
} from "@nestjs/common";

@Controller("license")
export class LicenseController {

  @Get("/web-twain")
  async getWebTwainLicenseKey() {
    if (process.env.WEB_TWAIN_LICENSE_KEY === undefined) {
      throw new Error("Missing WEB_TWAIN_LICENSE_KEY environment variable.");
    }
    return process.env.WEB_TWAIN_LICENSE_KEY;
  }
}
