"""Named Clean Architecture boundaries.

- Input boundaries: FastAPI controllers call application use cases.
- Output boundaries: use cases talk to repositories/gateways through Protocols.
- Presenters: routers serialize use-case output into HTTP responses.
"""

from app.application.interfaces.common_interfaces import UseCase

__all__ = ["UseCase"]
