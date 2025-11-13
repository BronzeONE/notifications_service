"""Пример использования сервиса уведомлений."""

from __future__ import annotations

import random

from notification_service.channels import DeliveryError, EmailChannel, SMSChannel, TelegramChannel
from notification_service.models import Notification, NotificationTarget
from notification_service.service import (
    DeliveryAttempt,
    NotificationDeliveryError,
    NotificationService,
    RetryPolicy,
)


def unreliable_sender_factory(channel_name: str, success_probability: float):
    """Создаёт отправителя, который случайно имитирует сбои доставки."""

    def sender(**kwargs) -> None:
        if random.random() > success_probability:
            raise DeliveryError(f"{channel_name} provider responded with an error.")
        print(f"[{channel_name}] Sent: {kwargs}")

    return sender


def monitor_attempt(*, notification: Notification, target: NotificationTarget, attempt: DeliveryAttempt) -> None:
    status = "success" if attempt.success else "failure"
    contact = (
        target.email
        if attempt.channel_name == "email"
        else target.phone_number
        if attempt.channel_name == "sms"
        else target.telegram_chat_id
    )
    print(
        f"[monitor] channel={attempt.channel_name} attempt={attempt.attempt_number} "
        f"status={status} contact={contact} error={attempt.error or '-'}"
    )


def main() -> None:
    email_channel = EmailChannel(unreliable_sender_factory("Email", success_probability=0.9))
    sms_channel = SMSChannel(unreliable_sender_factory("SMS", success_probability=0.7))
    telegram_channel = TelegramChannel(unreliable_sender_factory("Telegram", success_probability=0.8))

    retry_policy = RetryPolicy(max_attempts=3, initial_delay=0.2, backoff_factor=2.0)
    service = NotificationService(
        [email_channel, sms_channel, telegram_channel],
        retry_policy=retry_policy,
        monitor=monitor_attempt,
    )

    target = NotificationTarget(
        email="user@example.com",
        phone_number="+1234567890",
        telegram_chat_id="@exampleuser",
    )

    notification = Notification(
        subject="Account Alert",
        message="Your account has a new login from an unknown device.",
    )

    try:
        attempts = service.send(notification, target)
    except NotificationDeliveryError as exc:
        print("Notification failed.")
        for attempt in exc.messages:
            print(f"- {attempt}")
    else:
        print("Notification delivered successfully.")
        for attempt in attempts:
            status = "✅" if attempt.success else "❌"
            print(f"{status} {attempt.channel_name}")


if __name__ == "__main__":
    main()

