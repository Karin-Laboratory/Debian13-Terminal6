#!/usr/bin/env python3
"""Host-only control-plane state model; it never opens modem devices."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
import time
from typing import Callable, Iterable


class State(Enum):
    UNAVAILABLE = auto()
    DRIVER_PRESENT = auto()
    STARTING = auto()
    HS1 = auto()
    HS2 = auto()
    READY = auto()
    EXCEPTION = auto()
    STOPPED = auto()


@dataclass(frozen=True)
class Event:
    state: State
    timestamp: float
    reason: str = ""


class ControlError(RuntimeError):
    pass


class ReadOnlyMonitor:
    """Consumes supplied events only; no ioctl, node, SIM, NV, or radio access."""

    def __init__(self, source: Callable[[], Iterable[Event]]):
        self._source = source
        self.state = State.UNAVAILABLE
        self.history: list[Event] = []

    def poll_until_ready(self, timeout: float, *, clock=time.monotonic) -> Event:
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        deadline = clock() + timeout
        for event in self._source():
            if clock() >= deadline:
                raise TimeoutError("MD READY timeout")
            if event.timestamp < 0:
                raise ValueError("event timestamp must be non-negative")
            self.history.append(event)
            self.state = event.state
            if event.state is State.EXCEPTION:
                raise ControlError(event.reason or "modem entered exception")
            if event.state is State.READY:
                return event
            if event.state in (State.UNAVAILABLE, State.STOPPED):
                raise ControlError(f"monitor ended in {event.state.name}")
        self.state = State.UNAVAILABLE
        raise TimeoutError("event source ended before MD READY")


def synthetic_source(*events: Event) -> Callable[[], Iterable[Event]]:
    """Return a deterministic event source for host unit tests."""
    return lambda: iter(events)
