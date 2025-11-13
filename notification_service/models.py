from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Notification:
    "Описывает содержимое уведомления, которое нужно отправить."

    subject: str
    message: str


@dataclass(frozen=True)
class NotificationTarget:
    "Контактные данные пользователя для доставки уведомлений."

    email: Optional[str] = None
    phone_number: Optional[str] = None
    telegram_chat_id: Optional[str] = None

