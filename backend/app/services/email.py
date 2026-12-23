import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode

from app.core.config import Settings


def send_password_reset_email(settings: Settings, email: str, token: str) -> None:
    """Deliver reset instructions to the configured development SMTP mailbox."""
    origin = settings.frontend_origins[0].rstrip("/")
    reset_url = f"{origin}/reset-password#{urlencode({'token': token})}"
    message = EmailMessage()
    message["Subject"] = "Reset your TaskFlow AI password"
    message["From"] = settings.email_from
    message["To"] = email
    message.set_content(
        "A password reset was requested for this account. "
        f"Use this one-time link within {settings.password_reset_expire_minutes} minutes:\n\n"
        f"{reset_url}\n\nIf you did not request this, ignore this message."
    )
    with smtplib.SMTP(settings.email_host, settings.email_port, timeout=5) as smtp:
        smtp.send_message(message)
