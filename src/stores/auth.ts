import { HTTP_STATUS, raiseForStatus } from "@/api";
import { error, info } from "@tauri-apps/plugin-log";
import { create } from "zustand";
import { z } from "zod";
import { fetch } from "@tauri-apps/plugin-http";
import { jwtDecode } from "jwt-decode";
import { fromUnixTime, isBefore } from "date-fns";
import { UnauthorizedError } from "@/api/errors";
import { load, type Store } from "@tauri-apps/plugin-store";
import { VITE_AUTH_HOST } from "@/utils/env";
import camelcaseKeys from "camelcase-keys";
import * as Sentry from "@sentry/react";

const AUTH_HOST = new URL(VITE_AUTH_HOST);
const LOGIN_URL = new URL("/api/token", AUTH_HOST);
const USER_URL = new URL("/api/pharmacy", AUTH_HOST);
const REFRESH_URL = new URL("/api/token/refresh", AUTH_HOST);

export class RefreshTokenExpiredError extends UnauthorizedError {
  constructor(message: string) {
    super(message);
    this.name = "RefreshTokenExpiredError";
  }
}

export class InvalidCredentialsError extends UnauthorizedError {
  constructor(message: string) {
    super(message);
    this.name = "InvalidCredentialsError";
  }
}

const UserSchema = z.object({
  accountId: z.string(),
  email: z.string(),
  name: z.string(),
  permitNumber: z.string(),
  phone: z.string(),
  contactPerson: z.string(),
  address: z
    .object({
      street: z.string(),
      city: z.string(),
      province: z.string(),
      postalCode: z.string(),
      country: z.string(),
    })
    .nullable(),
});

export type User = z.infer<typeof UserSchema>;

const AuthStoreSchema = z.object({
  user: UserSchema,
  refreshToken: z.string(),
});

type AuthStore = z.infer<typeof AuthStoreSchema>;

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isLoggedIn: boolean;

  load: () => Promise<void>;
  logout: () => Promise<void>;
  login: (username: string, password: string) => Promise<void>;
  refresh: () => Promise<void>;
  isAccessTokenExpired: () => boolean;
  isRefreshTokenExpired: () => boolean;
  authFetch: (...args: Parameters<typeof fetch>) => ReturnType<typeof fetch>;
}

const LoginSchema = z.object({
  access: z.string(),
  refresh: z.string(),
});

const RefreshSchema = z.object({
  access: z.string(),
});

const EXPIRY_BUFFER_SECONDS = 30;

/**
 * Checks if the given token is expired.
 * @param token The token to check.
 * @returns If the token is expired.
 */
function isTokenExpired(token: string) {
  try {
    const { exp } = jwtDecode(token);
    if (exp === undefined) {
      throw new Error("Token has no expiration date.");
    }
    return isBefore(fromUnixTime(exp - EXPIRY_BUFFER_SECONDS), new Date());
  } catch (e) {
    error(`Failed to check if token is expired: ${e}`);
    console.error(e);
    return true;
  }
}

let store: Store | null = null;
let refreshPromise: Promise<void> | null = null;

async function getStore() {
  if (store === null) {
    store = await load("auth.json");
  }
  return store;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  isLoggedIn: false,

  async load() {
    info("Loading auth store...");

    const store = await getStore();

    const authStore = await store.get<AuthStore>("store");
    if (authStore === undefined) {
      info("No auth store found in the file system");
      get().logout();
      throw new UnauthorizedError("No auth store found in the file system");
    }

    info("Auth store loaded successfully");

    Sentry.setUser({
      id: authStore.user.accountId,
      username: authStore.user.name,
      email: authStore.user.email,
    });

    set({
      ...authStore,
      isLoggedIn: true,
    });
  },

  async logout() {
    info("Logging out...");
    set({ user: null, accessToken: null, refreshToken: null });

    Sentry.setUser(null);

    const store = await getStore();
    await store.clear();
    await store.save();

    set({ isLoggedIn: false });
    info("Logout successful");
  },

  async login(username, password) {
    info(`Sending login request to ${LOGIN_URL}...`);
    let response = await fetch(LOGIN_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ username, password }),
    });

    info(`Response status from ${LOGIN_URL}: ${response.status}`);

    if (response.status === HTTP_STATUS.UNAUTHORIZED) {
      throw new InvalidCredentialsError("Invalid username or password.");
    }

    raiseForStatus(response);

    const { access, refresh } = LoginSchema.parse(await response.json());

    info(`Sending pharmacy information request to ${USER_URL}...`);

    response = await fetch(USER_URL, {
      headers: {
        Authorization: `Bearer ${access}`,
      },
    });

    raiseForStatus(response);

    const user = UserSchema.parse(camelcaseKeys(await response.json()));

    set({
      user,
      accessToken: access,
      refreshToken: refresh,
      isLoggedIn: true,
    });

    Sentry.setUser({
      id: user.accountId,
      email: user.email,
      username: user.name,
    });

    info("Saving auth store...");

    const store = await getStore();
    await store.set("store", {
      user,
      refreshToken: refresh,
    });
    await store.save();

    info("Login successful");
  },

  async refresh() {
    if (refreshPromise !== null) {
      return refreshPromise;
    }

    refreshPromise = (async () => {
      try {
        if (!get().refreshToken) {
          await get().load();

          if (!get().refreshToken) {
            error(
              "Could not refresh access token due to missing refresh token",
            );
            await get().logout();
            throw new UnauthorizedError("No refresh token found");
          }
        }
        info("Refreshing access token...");

        const response = await fetch(REFRESH_URL, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ refresh: get().refreshToken }),
        });

        if (response.status === HTTP_STATUS.UNAUTHORIZED) {
          error("Refresh token expired");
          await get().logout();
          throw new RefreshTokenExpiredError("Refresh token expired.");
        }

        raiseForStatus(response);

        const { access } = RefreshSchema.parse(await response.json());
        set({ accessToken: access, isLoggedIn: true });

        info("Refreshed access token successfully");
      } finally {
        refreshPromise = null;
      }
    })();

    return refreshPromise;
  },

  isAccessTokenExpired() {
    const accessToken = get().accessToken;
    if (!accessToken) {
      return true;
    }

    return isTokenExpired(accessToken);
  },

  isRefreshTokenExpired() {
    const refreshToken = get().refreshToken;
    if (!refreshToken) {
      return true;
    }

    return isTokenExpired(refreshToken);
  },

  async authFetch(input, init) {
    let accessToken = get().accessToken;
    if (!accessToken || get().isAccessTokenExpired()) {
      await get().refresh();
      accessToken = get().accessToken;
    }

    info(`Sending ${init?.method ?? "GET"} request to ${input}...`);

    let response = await fetch(input, {
      ...init,
      headers: {
        ...init?.headers,
        Authorization: `Bearer ${accessToken}`,
      },
    });

    info(`Response status from ${input}: ${response.status}`);

    if (response.status === HTTP_STATUS.UNAUTHORIZED) {
      info("Access token expired");
      await get().refresh();

      const accessToken = get().accessToken;
      if (!accessToken) {
        throw new UnauthorizedError(
          "Access token shouldn't be null after refreshing",
        );
      }

      info(`Sending ${init?.method ?? "GET"} request to ${input}...`);

      response = await fetch(input, {
        ...init,
        headers: {
          ...init?.headers,
          Authorization: `Bearer ${accessToken}`,
        },
      });

      info(`Response status from ${input}: ${response.status}`);
    }

    return response;
  },
}));
