"""Send an EPUB file to a Kindle address via 163 SMTP."""

from __future__ import annotations

import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

SMTP_HOST = "smtp.163.com"
SMTP_PORT = 465  # SSL


def send(
    epub_path: Path,
    subject: str,
    email_163: str,
    auth_code: str,
    kindle_email: str,
) -> None:
    """Compose and deliver *epub_path* to *kindle_email* via 163 SMTP SSL.

    Raises RuntimeError with a user-friendly message on failure.
    """
    msg = MIMEMultipart()
    msg["From"] = email_163
    msg["To"] = kindle_email
    msg["Subject"] = subject
    msg.attach(MIMEText("Sent by book2kindle.", "plain"))

    with epub_path.open("rb") as fh:
        part = MIMEBase("application", "epub+zip")
        part.set_payload(fh.read())
    encoders.encode_base64(part)
    part.add_header(
        "Content-Disposition",
        "attachment",
        filename=epub_path.name,
    )
    msg.attach(part)

    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
            server.login(email_163, auth_code)
            server.send_message(msg)
    except smtplib.SMTPAuthenticationError as exc:
        raise RuntimeError(
            "163 SMTP auth failed. Check EMAIL_163_AUTH_CODE in config."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"SMTP error: {exc}") from exc
