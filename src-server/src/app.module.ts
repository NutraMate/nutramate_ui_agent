import { Module } from "@nestjs/common";
import { UpdateController } from "./update/update.controller";
import { LicenseController } from "./license/license.controller";
import { InstallerController } from "./installer/installer.controller";
import { ConfigModule } from "@nestjs/config";

@Module({
  imports: [ConfigModule.forRoot()],
  controllers: [UpdateController, LicenseController, InstallerController],
  // providers: [
  //   {
  //     provide: APP_GUARD,
  //     useClass: AuthGuard,
  //   },
  // ],
})
export class AppModule {}
