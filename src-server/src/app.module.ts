import { Module } from "@nestjs/common";
import { UpdateController } from "./update/update.controller";
import { LicenseController } from "./license/license.controller";
import { InstallerController } from "./installer/installer.controller";
import { ConfigModule } from "@nestjs/config";
import { FileModule } from "./shared/file/file.module";

@Module({
  imports: [ConfigModule.forRoot(), FileModule],
  controllers: [UpdateController, LicenseController, InstallerController],
  // providers: [
  //   {
  //     provide: APP_GUARD,
  //     useClass: AuthGuard,
  //   },
  // ],
})
export class AppModule {}
