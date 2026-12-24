import asyncio
from email.message import EmailMessage
import smtplib
import ssl

from app.config import settings


def mail_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_from)


async def send_verification(email: str, token: str) -> None:
    if not mail_configured():
        raise RuntimeError("SMTP is not configured")
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = email
    message["Subject"] = "Verify your Novus email"
    message.set_content(
        f"Verify your Novus account within 24 hours:\n"
        f"{settings.public_base_url.rstrip('/')}/#verify={token}\n"
    )

    def deliver() -> None:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password or "")
            smtp.send_message(message)

    await asyncio.to_thread(deliver)
