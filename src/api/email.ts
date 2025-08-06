import { VITE_EMAIL_HOST } from "@/utils/env";
import { raiseForStatus } from ".";
import { authFetch } from ".";

const EMAIL_URL = new URL("/api/email", new URL(VITE_EMAIL_HOST));

interface Email {
  to: string;
  subject: string;
  message: string;
}

/**
 * Send an email.
 *
 * @param email - The email to send.
 * @returns A promise that resolves when the email is sent.
 */
export async function send(email: Email) {
  const response = await authFetch(EMAIL_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(email),
  });

  raiseForStatus(response);
}
