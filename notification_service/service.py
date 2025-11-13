"Сервис уведомлений, управляющий последовательной доставкой по каналам." 
from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Iterable, List, Protocol, Sequence
from .channels import DeliveryError, NotificationChannel
from .models import Notification, NotificationTarget


class NotificationDeliveryError(RuntimeError):
    "Вбрасывается, если уведомление не удалось доставить ни по одному каналу."

    def __init__(self, messages: Sequence[str]) -> None:
        joined = "; ".join(messages) if messages else "Не удалось доставить уведомление неизвестной причины."
        super().__init__(joined)
        self.messages = list(messages)


@dataclass
class DeliveryAttempt:
    "Фиксирует результат одной попытки отправки уведомления."

    channel_name: str
    success: bool
    attempt_number: int = 1
    error: str | None = None


@dataclass(frozen=True)
class RetryPolicy:
    "Настраивает стратегию повторных попыток доставки."

    max_attempts: int = 1
    initial_delay: float = 0.0
    backoff_factor: float = 2.0


class MonitorCallback(Protocol):
    "Протокол колбэка для мониторинга попыток доставки."
    def __call__(
        self,
        *,
        notification: Notification,
        target: NotificationTarget,
        attempt: DeliveryAttempt,
    ) -> None:
        ...


class NotificationService:
    "Высокоуровневый сервис, выполняющий доставку уведомлений с fallback-логикой."
    def __init__(
        self,
        channels: Iterable[NotificationChannel],
        *,
        retry_policy: RetryPolicy | None = None,
        monitor: MonitorCallback | None = None,
    ) -> None:
        self._channels: List[NotificationChannel] = list(channels)
        if not self._channels:
            raise ValueError("At least one channel is required.")
        self._retry_policy = retry_policy or RetryPolicy()
        if self._retry_policy.max_attempts < 1:
            raise ValueError("Retry policy must allow at least one attempt.")
        self._monitor = monitor

    def send(self, notification: Notification, target: NotificationTarget) -> List[DeliveryAttempt]:
        "Пытается доставить уведомление по очереди доступных каналов."
        attempts: List[DeliveryAttempt] = []
        errors: List[str] = []

        for channel in self._channels:
            if not channel.can_send(target):
                attempt = DeliveryAttempt(channel.name, success=False, error="Contact missing")
                attempts.append(attempt)
                self._notify_monitor(notification, target, attempt)
                continue

            delay = self._retry_policy.initial_delay
            for attempt_index in range(1, self._retry_policy.max_attempts + 1):
                try:
                    channel.send(notification, target)
                except DeliveryError as exc:
                    error_message = f"{channel.name} attempt {attempt_index}: {exc}"
                    attempt = DeliveryAttempt(
                        channel.name,
                        success=False,
                        attempt_number=attempt_index,
                        error=str(exc),
                    )
                    attempts.append(attempt)
                    self._notify_monitor(notification, target, attempt)
                    errors.append(error_message)
                    if attempt_index < self._retry_policy.max_attempts:
                        if delay > 0:
                            time.sleep(delay)
                        delay *= self._retry_policy.backoff_factor
                        continue
                    break
                else:
                    attempt = DeliveryAttempt(channel.name, success=True, attempt_number=attempt_index)
                    attempts.append(attempt)
                    self._notify_monitor(notification, target, attempt)
                    return attempts

        raise NotificationDeliveryError(errors)

    def _notify_monitor(
        self,
        notification: Notification,
        target: NotificationTarget,
        attempt: DeliveryAttempt,
    ) -> None:
        if self._monitor is None:
            return
        try:
            self._monitor(notification=notification, target=target, attempt=attempt)
        except Exception:  # pragma: no cover - defensive hook
            pass

