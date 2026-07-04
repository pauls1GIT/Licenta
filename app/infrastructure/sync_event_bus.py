"""Infrastructure adapter: synchronous in-process event bus.

Implements the ``EventBus`` output port defined in the application layer.
Events are dispatched immediately, in subscription order, within the calling
thread — so handlers share the same transaction as the use case that published.

Handler return values are summed and returned by ``publish``.  This lets use
cases retrieve the total XP awarded without coupling to individual handlers.
"""
from __future__ import annotations

from typing import Any, Callable

from app.domain.domain_events import DomainEvent


class SyncEventBus:
    """Simple synchronous, in-process event dispatcher.

    Usage::

        bus = SyncEventBus()
        bus.subscribe(CriterionPassedEvent, handler.on_criterion_passed)
        xp = bus.publish(CriterionPassedEvent(...))
    """

    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable[[Any], int]]] = {}

    def subscribe(self, event_type: type, handler: Callable[[Any], int]) -> None:
        """Register *handler* to be called whenever an event of *event_type* is published."""
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event: DomainEvent) -> int:
        """Dispatch *event* to all registered handlers.

        Returns the sum of all integer return values from handlers (0 if none).
        """
        total = 0
        for handler in self._handlers.get(type(event), []):
            result = handler(event)
            if isinstance(result, int):
                total += result
        return total

