import { Module } from '@nestjs/common';
import { UpdateController } from './update/update.controller';

@Module({
  imports: [],
  controllers: [UpdateController],
})
export class AppModule {}
