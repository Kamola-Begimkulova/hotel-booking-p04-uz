"""P11 retry yordamchisi: exponential backoff, full jitter va deadline."""
from __future__ import annotations

import random
import time
from typing import Callable, TypeVar

T = TypeVar("T")


def retry_with_jitter(
    operation: Callable[[], T],
    *,
    max_attempts: int = 5,
    base_delay: float = 0.05,
    max_delay: float = 1.0,
    deadline_seconds: float = 2.0,
    clock: Callable[[], float] = time.monotonic,
    sleep_fn: Callable[[float], None] = time.sleep,
    uniform_fn: Callable[[float, float], float] = random.uniform,
) -> T:
    """Amalni exponential backoff + full jitter bilan vaqt chegarasigacha (deadline) qayta urinadi."""
    deadline = clock() + deadline_seconds
    last_error: Exception | None = None

    for attempt in range(max_attempts):
        try:
            return operation()
        except Exception as exc:
            last_error = exc
            if attempt == max_attempts - 1:
                break
            now = clock()
            remaining = deadline - now
            if remaining <= 0:
                break
            cap = min(max_delay, base_delay * (2**attempt))
            delay = min(remaining, uniform_fn(0.0, cap))
            if delay > 0:
                sleep_fn(delay)

    assert last_error is not None
    raise last_error
