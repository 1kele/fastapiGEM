import asyncio
import ssl
from email.message import EmailMessage

import aiosmtplib
from aiosmtplib import (
    SMTPConnectError,
    SMTPConnectTimeoutError,
    SMTPReadTimeoutError,
    SMTPServerDisconnected,
    SMTPTimeoutError,
)
from loguru import logger

from src.config import setting

MAX_ATTEMPTS = 3

RETRYABLE_EXCEPTIONS = (
    SMTPTimeoutError,
    SMTPConnectTimeoutError,
    SMTPReadTimeoutError,
    SMTPConnectError,
    SMTPServerDisconnected,
)


async def send_email(email_to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = f"Gem Scout <{setting.EMAIL_SENDER}>"
    msg["To"] = email_to
    msg["Subject"] = subject

    msg.set_content(body)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            async with aiosmtplib.SMTP(
                hostname=setting.SMTP_HOST,
                port=setting.SMTP_PORT,
                timeout=10,
                use_tls=True,
                tls_context=ssl.create_default_context(),
            ) as smtp_server:
                await smtp_server.login(setting.EMAIL_SENDER, setting.EMAIL_PASSWORD)
                await smtp_server.sendmail(
                    setting.EMAIL_SENDER, email_to, msg.as_string()
                )
                logger.info(
                    "Email notification regarding the creation of a request send"
                )
                return
        except RETRYABLE_EXCEPTIONS:
            logger.warning(f"Failed to send email attempt #{attempt}")
            if attempt == MAX_ATTEMPTS:
                raise
            await asyncio.sleep(0.1 * (2**attempt))
        except Exception:
            logger.exception("Failed to send email")
            raise
