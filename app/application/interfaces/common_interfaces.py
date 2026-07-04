from __future__ import annotations

from typing import Generic, Protocol, TypeVar

RequestT = TypeVar("RequestT")
ResponseT = TypeVar("ResponseT")


class UseCase(Protocol, Generic[RequestT, ResponseT]):
    """One input boundary + one output boundary.

    FastAPI controllers call execute(); the use case returns a response model
    or a plain dict that the presenter/router serializes.
    """

    def execute(self, request: RequestT) -> ResponseT: ...
