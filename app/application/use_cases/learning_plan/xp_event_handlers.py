"""Backward-compatibility re-export.

The XpAwardingHandler was originally specific to the learning plan.
It has since been promoted to an app-wide handler and now lives at:

    app.application.use_cases.xp_event_handlers

This module re-exports it so any existing import paths continue to work.
"""
from app.application.use_cases.xp_event_handlers import XpAwardingHandler

__all__ = ["XpAwardingHandler"]


