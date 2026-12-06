"""Notificações automáticas (WhatsApp/e-mail/in-app).

Estrutura preparada para integração com WhatsApp Business API e SMTP.
No momento em que as credenciais não estão configuradas, registra a notificação
como criada (is_sent=False) — o disparo real é feito pelos workers futuros.
"""
from datetime import datetime, timezone
import logging
import smtplib

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.base import Notification

logger = logging.getLogger(__name__)


def notify(
    db: Session,
    company_id: int,
    body: str,
    *,
    channel: str = Notification.Channel.system.value,
    target: str | None = None,
    subject: str | None = None,
    entity: str | None = None,
    entity_id: int | None = None,
) -> Notification:
    """Registra uma notificação. Tenta disparo real apenas se configurado."""
    note = Notification(
        company_id=company_id,
        channel=channel,
        target=target,
        subject=subject,
        body=body,
        entity=entity,
        entity_id=entity_id,
        is_sent=False,
    )
    db.add(note)
    db.flush()

    if channel == Notification.Channel.whatsapp:
        if settings.whatsapp_enabled and settings.whatsapp_token and settings.whatsapp_phone_number_id:
            try:
                _send_whatsapp(target, body)
                note.is_sent = True
                note.sent_at = datetime.now(timezone.utc)
            except httpx.HTTPError:
                logger.exception("Falha ao enviar notificação por WhatsApp")
        else:
            logger.warning("Notificação WhatsApp pendente: integração não configurada")
    elif channel == Notification.Channel.email:
        if settings.smtp_host and settings.smtp_user and settings.smtp_password and settings.smtp_from:
            try:
                _send_email(target, subject or "", body)
                note.is_sent = True
                note.sent_at = datetime.now(timezone.utc)
            except (OSError, smtplib.SMTPException):
                logger.exception("Falha ao enviar notificação por e-mail")
        else:
            logger.warning("Notificação por e-mail pendente: integração não configurada")
    elif channel == Notification.Channel.system:
        logger.info("Notificação interna registrada; entrega ainda não implementada")
    else:
        logger.warning("Notificação pendente: canal desconhecido %r", channel)

    db.commit()
    return note


def _send_whatsapp(phone: str | None, body: str) -> None:
    """Dispacho via WhatsApp Business API (Cloud API). Mock seguro se não configurado."""
    import httpx

    url = f"https://graph.facebook.com/v18.0/{settings.whatsapp_phone_number_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "text",
        "text": {"body": body},
    }
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_token}",
        "Content-Type": "application/json",
    }
    resp = httpx.post(url, json=payload, headers=headers, timeout=10)
    resp.raise_for_status()


def _send_email(to: str | None, subject: str, body: str) -> None:
    import smtplib
    from email.mime.text import MIMEText

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = to or ""
    with smtplib.SMTP(settings.smtp_host, 587) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


def notify_whatsapp(db: Session, company_id: int, phone: str | None, body: str, **kw) -> Notification:
    return notify(db, company_id, body, channel=Notification.Channel.whatsapp.value, target=phone, **kw)


def notify_email(db: Session, company_id: int, email: str | None, subject: str, body: str, **kw) -> Notification:
    return notify(
        db, company_id, body,
        channel=Notification.Channel.email.value, target=email, subject=subject, **kw,
    )
