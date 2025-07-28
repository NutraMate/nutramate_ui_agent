import { Module } from "@nestjs/common";
import { UpdateController } from "./update/update.controller";
import { LicenseController } from "./license/license.controller";
import { ConfigModule } from "@nestjs/config";
import { APP_GUARD } from "@nestjs/core";
import { AuthGuard } from "./auth.guard";

@Module({
  imports: [ConfigModule.forRoot()],
  controllers: [UpdateController, LicenseController],
  providers: [
    {
      provide: APP_GUARD,
      useClass: AuthGuard,
    },
  ],
})
export class AppModule {}
