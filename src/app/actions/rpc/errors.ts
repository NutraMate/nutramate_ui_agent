/**
 * Error codes for RPC errors.
 */
export enum ErrorCode {
  PARSE_ERROR = -32700,
  INVALID_REQUEST = -32600,
  METHOD_NOT_FOUND = -32601,
  INVALID_PARAMS = -32602,
  INTERNAL_ERROR = -32603,

  SERVER_ERROR_MIN = -32099,
  SERVER_ERROR_MAX = -32000,
}

/**
 * Base class for RPC errors.
 */
export class RpcError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "RPCError";
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

/**
 * An error occurred on the server while parsing the JSON text
 */
export class ParseError extends RpcError {
  constructor(message: string) {
    super(message);
    this.name = "ParseError";
  }
}

/**
 * The JSON sent is not a valid request object
 */
export class InvalidRequestError extends RpcError {
  constructor(message: string) {
    super(message);
    this.name = "InvalidRequestError";
  }
}

/**
 * The method does not exist / is not available
 */
export class MethodNotFoundError extends RpcError {
  constructor(message: string) {
    super(message);
    this.name = "MethodNotFoundError";
  }
}

/**
 * Invalid method parameter(s)
 */
export class InvalidParamsError extends RpcError {
  constructor(message: string) {
    super(message);
    this.name = "InvalidParamsError";
  }
}

/**
 * Internal JSON-RPC error
 */
export class InternalError extends RpcError {
  constructor(message: string) {
    super(message);
    this.name = "InternalError";
  }
}

/**
 * Internal server error
 */
export class ServerError extends RpcError {
  constructor(message: string) {
    super(message);
    this.name = "ServerError";
  }
}
