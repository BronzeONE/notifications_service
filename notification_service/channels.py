from __future__ import annotations
import abc
from typing import Protocol
from .models import Notification, NotificationTarget


class DeliveryError(RuntimeError):
    "Возникает, если канал доставки завершился безвозвратной ошибкой."


class NotificationChannel(abc.ABC):
    "Абстрактный базовый класс для каналов уведомлений."

    name: str

    def __init__(self, name: str) -> None:
        self.name = name

    @abc.abstractmethod
    def can_send(self, target: NotificationTarget) -> bool:
        "Возвращает True, если канал может отправить уведомление указанному пользователю."

    @abc.abstractmethod
    def send(self, notification: Notification, target: NotificationTarget) -> None:
        "Пытается отправить уведомление; при неудаче выбрасывает DeliveryError."


class EmailSender(Protocol):
    "Протокол для зависимостей, отправляющих электронные письма."

    def __call__(self, *, subject: str, body: str, to: str) -> None:
        ...


class SMSSender(Protocol):
    "Протокол для отправки SMS-сообщений."

    def __call__(self, *, body: str, to: str) -> None:
        ...


class TelegramSender(Protocol):
    "Протокол для отправки сообщений в Telegram."

    def __call__(self, *, body: str, chat_id: str) -> None:
        ...


class EmailChannel(NotificationChannel):
    "Канал уведомлений по электронной почте."

    def __init__(self, sender: EmailSender) -> None:
        super().__init__(name="email")
        self._sender = sender

    def can_send(self, target: NotificationTarget) -> bool:
        return bool(target.email)

    def send(self, notification: Notification, target: NotificationTarget) -> None:
        if not target.email:
            raise DeliveryError("No email address provided.")
        try:
            self._sender(subject=notification.subject, body=notification.message, to=target.email)
        except Exception as exc:  # pragma: no cover - protective wrapper
            raise DeliveryError(str(exc)) from exc


class SMSChannel(NotificationChannel):
    "Канал уведомлений через SMS."

    def __init__(self, sender: SMSSender) -> None:
        super().__init__(name="sms")
        self._sender = sender

    def can_send(self, target: NotificationTarget) -> bool:
        return bool(target.phone_number)

    def send(self, notification: Notification, target: NotificationTarget) -> None:
        if not target.phone_number:
            raise DeliveryError("No phone number provided.")
        try:
            self._sender(body=notification.message, to=target.phone_number)
        except Exception as exc:  # pragma: no cover - protective wrapper
            raise DeliveryError(str(exc)) from exc


class TelegramChannel(NotificationChannel):
    "Канал уведомлений в Telegram."

    def __init__(self, sender: TelegramSender) -> None:
        super().__init__(name="telegram")
        self._sender = sender

    def can_send(self, target: NotificationTarget) -> bool:
        return bool(target.telegram_chat_id)

    def send(self, notification: Notification, target: NotificationTarget) -> None:
        if not target.telegram_chat_id:
            raise DeliveryError("No telegram chat id provided.")
        try:
            self._sender(body=notification.message, chat_id=target.telegram_chat_id)
        except Exception as exc:  # pragma: no cover - protective wrapper
            raise DeliveryError(str(exc)) from exc

