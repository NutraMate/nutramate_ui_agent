import { Module } from "@nestjs/common";
import { UpdateController } from "./update/update.controller";
import { LicenseController } from "./license/license.controller";
import { ConfigModule } from "@nestjs/config";

@Module({
  imports: [ConfigModule.forRoot()],
  controllers: [UpdateController, LicenseController],
})
export class AppModule {}
