"use server";

import { sio } from "@/server";
import { cookies } from "next/headers";
import type { z } from "zod";
import { JsonRpcResponseSchema } from "./schema";
import {
  ErrorCode,
  InternalError,
  InvalidParamsError,
  InvalidRequestError,
  MethodNotFoundError,
  ParseError,
  RpcError,
  ServerError,
} from "./errors";

interface ErrorResponse {
  code: number;
  message: string;
}

const CLIENT_ID_KEY = "client_id";

/**
 * Retrieves the client_id cookie from the request headers.
 *
 * @returns The client_id string from the cookie.
 *
 * @throws An error if the client_id cookie is not present in the request headers.
 */
export async function getClientId(): Promise<string> {
  const cookieStore = await cookies();

  const clientId = cookieStore.get(CLIENT_ID_KEY);

  if (clientId === undefined) {
    throw new Error(`Missing '${CLIENT_ID_KEY}' cookie`);
  }
  return clientId.value;
}

export async function getSocket() {
  const clientId = await getClientId();
  const socket = sio.sockets.sockets.get(clientId);
  if (socket === undefined) {
    throw new Error(`Socket not found with id '${clientId}'`);
  }
  return socket;
}

function raise(error: ErrorResponse): never {
  switch (error.code) {
    case ErrorCode.PARSE_ERROR:
      throw new ParseError(error.message);
    case ErrorCode.INVALID_REQUEST:
      throw new InvalidRequestError(error.message);
    case ErrorCode.METHOD_NOT_FOUND:
      throw new MethodNotFoundError(error.message);
    case ErrorCode.INVALID_PARAMS:
      throw new InvalidParamsError(error.message);
    case ErrorCode.INTERNAL_ERROR:
      throw new InternalError(error.message);
  }

  if (
    error.code >= ErrorCode.SERVER_ERROR_MIN &&
    error.code <= ErrorCode.SERVER_ERROR_MAX
  ) {
    throw new ServerError(error.message);
  }

  throw new RpcError(error.message);
}

/**
 * Executes a JSON-RPC method on the client and returns the parsed response.
 *
 * @template T - The expected return type of the method.
 * @param method - The name of the JSON-RPC method to be called.
 * @param args - An array of arguments to be passed to the method.
 * @param schema - A Zod schema to validate and parse the response result.
 * @param timeout - Optional timeout in milliseconds for the request. Defaults to 5000ms.
 * @returns A promise that resolves to the parsed response result.
 *
 * @throws {ParseError} If the response contains a parse error.
 * @throws {InvalidRequestError} If the response indicates an invalid request.
 * @throws {MethodNotFoundError} If the method is not found.
 * @throws {InvalidParamsError} If the parameters are invalid.
 * @throws {InternalError} If an internal error occurs.
 * @throws {ServerError} If the error code is within the server error range.
 * @throws {RpcError} For any other RPC related error.
 */

export async function execute<T>(
  method: string,
  args: unknown[],
  schema: z.ZodType<T>,
  timeout = 5000,
): Promise<T> {
  const socket = await getSocket();
  const ack = await socket.timeout(timeout).emitWithAck(method, args);

  const response = JsonRpcResponseSchema.parse(ack);
  if ("error" in response) {
    raise(response.error);
  }

  return schema.parse(response.result);
}

/**
 * Initializes the RPC system
 *
 * @param clientId - The client identifier
 */

export async function init(clientId: string) {
  const cookieStore = await cookies();

  cookieStore.set({
    name: CLIENT_ID_KEY,
    value: clientId,
    httpOnly: true,
    secure: false,
    sameSite: "lax",
  });
}

/**
 * Checks if the RPC system is initialized
 *
 * @returns A promise that resolves to true if the RPC system
 * is initialized, false otherwise
 */
export async function isInitialized() {
  const cookieStore = await cookies();
  return cookieStore.has(CLIENT_ID_KEY);
}
