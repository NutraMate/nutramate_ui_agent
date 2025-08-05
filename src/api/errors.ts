/**
 * Base class for API errors.
 */
export class APIError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "APIError";
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

/**
 * Thrown when the API is not temporarily available.
 */
export class NotAvailableError extends APIError {
  constructor(message: string = "API is currently not available.") {
    super(message);
    this.name = "NotAvailableError";
  }
}

/**
 * Thrown when a rate limit is exceeded.
 */
export class RateLimitError extends APIError {
  constructor(message: string = "Rate limit exceeded.") {
    super(message);
    this.name = "RateLimitError";
  }
}

/**
 * Thrown when the agent automation failed.
 */
export class AgentError extends APIError {
  returnCode: number;

  constructor(message: string, returnCode: number) {
    super(message);
    this.name = "AgentError";
    this.returnCode = returnCode;
  }
}

/**
 * Base class for authentication errors.
 */
export class UnauthorizedError extends APIError {
  constructor(message: string = "Unauthorized.") {
    super(message);
    this.name = "UnauthorizedError";
  }
}
