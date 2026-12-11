"""Slow down password guessing: after too many failed sign-ins, an email address
is locked for a while. The counts are kept in memory, which suits a single server."""

import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException

MAX_FAILURES = int(os.getenv("LOGIN_MAX_FAILURES", "8"))
WINDOW_SECONDS = 15 * 60

_failures: dict[str, deque] = defaultdict(deque)


def _recent(key: str) -> deque:
    attempts, now = _failures[key], time.monotonic()
    while attempts and now - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()
    return attempts


def check(key: str) -> None:
    if len(_recent(key)) >= MAX_FAILURES:
        raise HTTPException(
            status_code=429,
            detail="Too many failed sign-in attempts. Please wait 15 minutes and try again.",
        )


def record_failure(key: str) -> None:
    _recent(key).append(time.monotonic())


def reset(key: str) -> None:
    _failures.pop(key, None)
