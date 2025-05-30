/**
 * Base class for API errors.
 */
export class APIError extends Error {
  constructor(message: string) {
    super(message);
    this.name = new.target.name;
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

/**
 * Thrown when the API is not temporarily available.
 */
export class NotAvailableError extends APIError {}

/**
 * Thrown when extracting a prescription from an image failed.
 */
export class PrescriptionError extends APIError {}

/**
 * Thrown when a rate limit is exceeded.
 */
export class RateLimitError extends APIError {}

/**
 * Thrown when the Kroll automation failed.
 */
export class KrollError extends APIError {}

/**
 * Base class for authentication errors.
 */
export class UnauthorizedError extends APIError {}

/**
 * Thrown when a token is not found in the cookie.
 */
export class TokenNotFoundError extends UnauthorizedError {}

/**
 * Thrown when a refresh token is expired.
 */
export class RefreshTokenExpiredError extends UnauthorizedError {}

/**
 * Thrown when either the username or password is incorrect.
 */
export class InvalidCredentialsError extends UnauthorizedError {}
