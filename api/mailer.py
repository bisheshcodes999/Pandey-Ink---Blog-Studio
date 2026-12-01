"""Outgoing email (password resets) over plain SMTP.

SMTP is the one integration every mail provider supports, so the same
code works with Gmail, Outlook/Microsoft 365, Zoho, SendGrid, Brevo,
Mailgun, Amazon SES, a company mail server... -- only the SMTP_* env
vars change (see api/settings.py and README "Password reset email").

With SMTP_HOST unset (local dev), messages are logged to the API console
instead, so the full reset flow can be used without any mail account.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from api import settings

log = logging.getLogger("api.mailer")
if not log.handlers:  # make sure dev-mode emails are visible in the uvicorn console
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(levelname)s:     %(message)s"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)
    log.propagate = False


class EmailNotConfigured(RuntimeError):
    pass


def email_enabled() -> bool:
    return bool(settings.SMTP_HOST)


def send_email(to: str, subject: str, text: str, html: str | None = None) -> None:
    """Send one email. Raises on SMTP errors (callers decide what to do).
    In dev mode (no SMTP_HOST) it logs the message instead."""
    if not email_enabled():
        log.warning(
            "SMTP_HOST is not set, so this email was NOT sent. It would have gone to %s:\n"
            "Subject: %s\n%s",
            to, subject, text,
        )
        return
    if not settings.SMTP_FROM:
        raise EmailNotConfigured("Set SMTP_FROM (or SMTP_USERNAME) to send email.")

    msg = EmailMessage()
    msg["From"] = formataddr((settings.SMTP_FROM_NAME, settings.SMTP_FROM))
    msg["To"] = to
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=settings.SMTP_FROM.split("@")[-1] or None)
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")

    context = ssl.create_default_context()
    if settings.SMTP_SECURITY == "ssl":
        server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20, context=context)
    else:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20)
    try:
        server.ehlo()
        if settings.SMTP_SECURITY == "starttls":
            server.starttls(context=context)
            server.ehlo()
        if settings.SMTP_USERNAME:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(msg)
    finally:
        try:
            server.quit()
        except Exception:  # noqa: BLE001
            pass
