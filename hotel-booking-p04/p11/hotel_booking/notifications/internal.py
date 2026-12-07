"""Notifications modulining ichki kodi: Email, SMS, SlowEmailSender va QueuedNotifier."""
from __future__ import annotations

import queue
import threading
import time

from . import ConfirmationMessage, NotificationCounts, Notifier


# Simulyatsiya: hech narsa yubormaydi va tarmoq kerak emas.
class EmailSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        self.sent += 1


# Sekin pochta serveri simulyatsiyasi (P10, 1-qadam).
class SlowEmailSender:
    def __init__(self, delay_seconds: float = 1.0) -> None:
        self.delay_seconds = delay_seconds
        self.sent = 0

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        time.sleep(self.delay_seconds)
        self.sent += 1


# Simulyatsiya: SMS ham yubormaydi.
class SmsSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        self.sent += 1


# R6: bir nechta jo'natuvchini birlashtiradi. Biri xato bersa, qolganlari ishlaydi va bron yo'qolmaydi.
class CompositeNotifier:
    def __init__(self, *senders: Notifier) -> None:
        self.senders = senders
        self.failures: list[Exception] = []

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        for sender in self.senders:
            try:
                sender.send_confirmation(message)
            except Exception as error:  # xatoni yo'qotmaymiz, saqlab qo'yamiz
                self.failures.append(error)


# P10: chegaralangan navbat + fon worker. Navbat to'lsa ham bronni bloklamaydi (backpressure).
class QueuedNotifier:
    def __init__(self, inner: Notifier, max_queue_size: int = 8) -> None:
        self._inner = inner
        self._queue: queue.Queue[ConfirmationMessage | None] = queue.Queue(maxsize=max(0, max_queue_size))
        self._lock = threading.Lock()
        self._queued = 0
        self._completed = 0
        self._rejected = 0
        self._active = 0
        self._stopped = False
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        with self._lock:
            if self._stopped:
                self._rejected += 1
                return
            try:
                self._queue.put_nowait(message)
                self._queued += 1
            except queue.Full:
                self._rejected += 1

    def counts(self) -> NotificationCounts:
        with self._lock:
            return NotificationCounts(
                queued=self._queued,
                completed=self._completed,
                rejected=self._rejected,
                in_flight=self._queue.qsize() + self._active,
            )

    def drain(self, timeout: float = 10.0) -> None:
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
        # Sentinel navbatga kirguncha kutamiz (agar to'la bo'lsa worker joy bo'shatadi).
        self._queue.put(None, timeout=timeout)
        self._worker.join(timeout=timeout)

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                self._queue.task_done()
                break
            with self._lock:
                self._active += 1
            try:
                self._inner.send_confirmation(item)
            except Exception:
                pass  # R6: xato bronni yo'qotmaydi
            finally:
                with self._lock:
                    self._active -= 1
                    self._completed += 1
                self._queue.task_done()
