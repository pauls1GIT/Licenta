"""Output port: EventBus interface.

The application layer publishes domain events through this port.
Infrastructure provides the concrete adapter (e.g. SyncEventBus).

Returning `int` from `publish` is a pragmatic convenience: each listener
may return the XP it awarded, which is summed and surfaced back to the
controller so the API response can still include `xp_awarded`.
"""
from __future__ import annotations

from typing import Protocol

from app.domain.domain_events import DomainEvent


class EventBus(Protocol):
    """Single method port for dispatching domain events."""

    def publish(self, event: DomainEvent) -> int:
        """Publish *event* to all registered handlers.

        Returns the total XP awarded across all handlers (0 if none awarded any).
        Implementations must guarantee synchronous, in-order delivery.
        """
        ...

