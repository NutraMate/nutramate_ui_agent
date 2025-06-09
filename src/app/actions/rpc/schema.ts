import { z } from "zod";

export const JsonRpcErrorSchema = z.object({
  code: z.number(),
  message: z.string(),
  data: z.unknown().optional(),
});

export type JsonRpcError = z.infer<typeof JsonRpcErrorSchema>;

export const JsonRpcSuccessResponseSchema = z.object({
  jsonrpc: z.literal("2.0"),
  result: z.unknown(),
});

export type JsonRpcSuccessResponse = z.infer<
  typeof JsonRpcSuccessResponseSchema
>;

export const JsonRpcErrorResponse = z.object({
  jsonrpc: z.literal("2.0"),
  error: JsonRpcErrorSchema,
});

export const JsonRpcResponseSchema = z.union([
  JsonRpcSuccessResponseSchema,
  JsonRpcErrorResponse,
]);

export type JsonRpcResponse = z.infer<typeof JsonRpcResponseSchema>;
