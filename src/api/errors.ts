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
  constructor(message: string) {
    super(message);
    this.name = "NotAvailableError";
  }
}

/**
 * Thrown when extracting a prescription from an image failed.
 */
export class PrescriptionError extends APIError {
  constructor(message: string) {
    super(message);
    this.name = "PrescriptionError";
  }
}

/**
 * Thrown when a rate limit is exceeded.
 */
export class RateLimitError extends APIError {
  constructor(message: string) {
    super(message);
    this.name = "RateLimitError";
  }
}

/**
 * Thrown when the Kroll automation failed.
 */
export class KrollError extends APIError {
  constructor(message: string) {
    super(message);
    this.name = "KrollError";
  }
}

/**
 * Base class for authentication errors.
 */
export class UnauthorizedError extends APIError {
  constructor(message: string) {
    super(message);
    this.name = "UnauthorizedError";
  }
}

/**
 * Thrown when a token is not found in the cookie.
 */
export class TokenNotFoundError extends UnauthorizedError {
  constructor(message: string) {
    super(message);
    this.name = "TokenNotFoundError";
  }
}

/**
 * Thrown when a refresh token is expired.
 */
export class RefreshTokenExpiredError extends UnauthorizedError {
  constructor(message: string) {
    super(message);
    this.name = "RefreshTokenExpiredError";
  }
}

/**
 * Thrown when either the username or password is incorrect.
 */
export class InvalidCredentialsError extends UnauthorizedError {
  constructor(message: string) {
    super(message);
    this.name = "InvalidCredentialsError";
  }
}
