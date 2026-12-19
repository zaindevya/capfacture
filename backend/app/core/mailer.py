"""Pluggable transactional mailer (local SMTP / Mailpit for R&D, Brevo HTTP API for EU prod)."""

from __future__ import annotations

import asyncio
import html
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage as StdEmailMessage
from email.utils import formataddr
from typing import Protocol

import httpx

from app.config import settings


@dataclass(frozen=True)
class EmailMessage:
    """Outgoing transactional email payload."""

    to_email: str
    subject: str
    text_body: str
    html_body: str


class Mailer(Protocol):
    """Protocol for transactional email backends."""

    async def send(self, message: EmailMessage) -> None:
        """Send an email message."""


class SmtpMailer:
    """SMTP mailer for local Mailpit R&D (0 EUR) or standard SMTP relays."""

    def __init__(
        self,
        *,
        host: str = settings.smtp_host,
        port: int = settings.smtp_port,
        username: str = settings.smtp_username,
        password: str = settings.smtp_password,
        use_tls: bool = settings.smtp_use_tls,
        from_email: str = settings.email_from,
        from_name: str = settings.email_from_name,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.use_tls = use_tls
        self.from_email = from_email
        self.from_name = from_name

    def _send_sync(self, message: EmailMessage) -> None:
        mime = StdEmailMessage()
        mime["Subject"] = message.subject
        mime["From"] = formataddr((self.from_name, self.from_email))
        mime["To"] = message.to_email
        mime.set_content(message.text_body)
        mime.add_alternative(message.html_body, subtype="html")

        with smtplib.SMTP(self.host, self.port, timeout=10) as client:
            if self.use_tls:
                client.starttls()
            if self.username:
                client.login(self.username, self.password)
            client.send_message(mime)

    async def send(self, message: EmailMessage) -> None:
        """Send an email over SMTP without blocking the event loop."""
        await asyncio.to_thread(self._send_sync, message)


class BrevoMailer:
    """Brevo transactional HTTP API mailer for EU production."""

    def __init__(
        self,
        *,
        api_key: str = settings.brevo_api_key,
        api_url: str = settings.brevo_api_url,
        from_email: str = settings.email_from,
        from_name: str = settings.email_from_name,
    ) -> None:
        self.api_key = api_key
        self.api_url = api_url
        self.from_email = from_email
        self.from_name = from_name

    async def send(self, message: EmailMessage) -> None:
        """Send an email via Brevo's v3 transactional SMTP API."""
        if not self.api_key:
            raise RuntimeError("BREVO_API_KEY est requis lorsque EMAIL_PROVIDER=brevo.")

        payload = {
            "sender": {"name": self.from_name, "email": self.from_email},
            "to": [{"email": message.to_email}],
            "subject": message.subject,
            "textContent": message.text_body,
            "htmlContent": message.html_body,
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                self.api_url,
                headers={"api-key": self.api_key, "Accept": "application/json"},
                json=payload,
            )
            resp.raise_for_status()


def get_mailer() -> Mailer:
    """FastAPI dependency returning the configured mailer backend."""
    if settings.email_provider == "brevo":
        return BrevoMailer()
    return SmtpMailer()


def build_magic_link_email(to_email: str, verify_url: str) -> EmailMessage:
    """Build the French passwordless magic-link login email."""
    escaped_url = html.escape(verify_url, quote=True)
    subject = "Votre lien de connexion CapFacture"
    text_body = (
        "Bonjour,\n\n"
        "Cliquez sur le lien ci-dessous pour accéder à votre espace CapFacture "
        "(valable 15 minutes, usage unique) :\n\n"
        f"{verify_url}\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet e-mail.\n\n"
        "—\n"
        "CapFacture — Solution Compatible de pré-contrôle (non Plateforme Agréée).\n"
    )
    html_body = (
        '<div style="font-family:system-ui,-apple-system,sans-serif;color:#0f172a;max-width:560px">'
        '<h2 style="margin:0 0 12px;font-size:18px;">Connexion à votre espace CapFacture</h2>'
        '<p style="margin:0 0 16px;line-height:1.5;">'
        "Cliquez sur le bouton ci-dessous pour vous connecter à votre espace "
        "(lien à usage unique valable <strong>15 minutes</strong>)."
        "</p>"
        f'<p style="margin:0 0 20px;"><a href="{escaped_url}" '
        'style="display:inline-block;background:#1d4ed8;color:#ffffff;padding:10px 18px;'
        'border-radius:8px;text-decoration:none;font-weight:600;">'
        "Se connecter à CapFacture</a></p>"
        '<p style="margin:0 0 16px;font-size:13px;color:#475569;">'
        "Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet e-mail."
        "</p>"
        '<hr style="border:none;border-top:1px solid #e2e8f0;margin:16px 0;" />'
        '<p style="margin:0;font-size:12px;color:#64748b;">'
        "CapFacture — Solution Compatible de pré-contrôle (non Plateforme Agréée)."
        "</p>"
        "</div>"
    )
    return EmailMessage(
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )
