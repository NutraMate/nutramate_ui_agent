"""Email API."""

import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

from api.exceptions import EmailError

load_dotenv()

SMTP_SERVER = os.environ["SMTP_SERVER"]
SMTP_PORT = int(os.environ["SMTP_PORT"])
EMAIL_ADDRESS = os.environ["EMAIL_ADDRESS"]
EMAIL_PASSWORD = os.environ["EMAIL_PASSWORD"]


def send(body: str) -> None:
    """Send an email to Nutramate AI.

    :param body: Body of the email
    """
    msg = EmailMessage()
    msg["Subject"] = "Feedback from NutraMate AI Web App"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = EMAIL_ADDRESS
    msg.set_content(body)

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        try:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)
        except smtplib.SMTPException as e:
            raise EmailError("Failed to send email") from e
