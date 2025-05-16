"""Email API."""

import logging
import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

from nutramate_ui_agent.utils import is_testing

if not load_dotenv():
    raise RuntimeError("Failed to load environment variables")

logger = logging.getLogger(__name__)

SMTP_SERVER = os.environ["SMTP_SERVER"]
SMTP_PORT = int(os.environ["SMTP_PORT"])
EMAIL_ADDRESS = os.environ["EMAIL_ADDRESS"]
EMAIL_PASSWORD = os.environ["EMAIL_PASSWORD"]


def _is_testing() -> bool:
    return is_testing()


def send(body: str) -> None:
    """Send an email to Nutramate AI.

    :param body: Body of the email
    """
    msg = EmailMessage()
    msg["Subject"] = "Feedback from NutraMate AI Web App"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = EMAIL_ADDRESS
    msg.set_content(body)

    if _is_testing():  # pragma: no cover
        logger.info("Simulating sending email: %s", msg.get_content())
        return

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)

    logger.info("Email sent: %s", msg.get_content())
