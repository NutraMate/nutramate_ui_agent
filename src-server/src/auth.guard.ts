import {
  type CanActivate,
  type ExecutionContext,
  Injectable,
  UnauthorizedException,
} from "@nestjs/common";

// biome-ignore lint/style/useImportType: It won't work if we only import its type
import { ConfigService } from "@nestjs/config";
import type { Request } from "express";

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(private configService: ConfigService) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<Request>();
    const authHeader = request.headers.authorization;

    if (!authHeader || !authHeader.startsWith("Bearer ")) {
      throw new UnauthorizedException("No token provided");
    }

    const token = authHeader.replace("Bearer ", "").trim();

    const authHost = this.configService.get<string>("AUTH_HOST");

    if (!authHost) {
      throw new Error("Missing AUTH_HOST environment variable.");
    }

    const verifyUrl = new URL("/token/verify", authHost);

    const response = await fetch(verifyUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ token }),
    });

    if (response.status === 200) {
      return true;
    }

    if (response.status === 401) {
      throw new UnauthorizedException("Invalid token");
    }

    throw new Error(
      `Failed to verify token: (${response.statusText}) ${await response.text()}`,
    );
  }
}
