import json
from abc import abstractmethod
from collections.abc import Mapping
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from typing import Any, Final, Self, override


@dataclass(frozen=True)
class RequestInfo:
    url: str
    method: str
    headers: Mapping[str, str]


class Response(AbstractAsyncContextManager):
    request: Final[RequestInfo]
    status: Final[int]
    reason: Final[str | None]
    headers: Final[Mapping[str, str]]

    content_type: Final[str]
    content_length: Final[int | None]

    @property
    def ok(self) -> bool:
        """Returns ``True`` if ``status`` is less than ``400``, ``False`` if not.

        This is **not** a check for ``200 OK`` but a check that the response
        status is under 400.
        """
        return self.status < 400

    def __init__(
        self,
        request: RequestInfo,
        status: int,
        reason: str | None,
        headers: Mapping[str, str],
        content_type: str,
        content_length: int | None,
    ) -> None:
        self.request = request
        self.status = status
        self.reason = reason
        self.headers = headers
        self.content_type = content_type
        self.content_length = content_length

    @override
    async def __aenter__(self) -> Self:
        return self

    @override
    async def __aexit__(self, *args) -> None:
        await self.close()

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def read(self) -> bytes: ...

    @abstractmethod
    async def text(self, encoding: str | None = None) -> str: ...

    @abstractmethod
    async def json(self, encoding: str | None = None) -> Any: ...

    async def raise_for_status(self) -> None:
        if not self.ok:
            assert self.reason is not None

            raise HttpResponseError(
                self.request,
                self.status,
                self.reason,
                self.headers,
                self.content_type,
                self.content_length,
                await self.read(),
            )


class HttpResponseError(Exception):
    request: Final[RequestInfo]
    status: Final[int]
    message: Final[str]
    headers: Final[Mapping[str, str] | None]

    content_type: Final[str]
    content_length: Final[int | None]
    body: Final[bytes]

    def __init__(
        self,
        request: RequestInfo,
        status: int,
        message: str,
        headers: Mapping[str, str] | None,
        content_type: str,
        content_length: int | None,
        body: bytes,
    ) -> None:
        self.request = request
        self.status = status
        self.message = message
        self.headers = headers
        self.content_type = content_type
        self.content_length = content_length
        self.body = body

    def body_to_text(self) -> str:
        return self.body.decode()

    def body_to_json(self) -> Any:
        body = self.body.strip()
        return json.loads(body) if body is not None else None

    def __str__(self) -> str:
        return f"{self.status}, message={self.message!r}, url={self.request.url!r}, request={self.request!r}"

    def __repr__(self) -> str:
        args = f"{self.request!r}"

        if self.status != 0:
            args += f", status={self.status!r}"

        if self.message != "":
            args += f", message={self.message!r}"

        if self.headers is not None:
            args += f", headers={self.headers!r}"

        args += f", content_type={self.content_type!r}"

        if self.content_length is not None:
            args += f", content_length={self.content_length!r}"

        return f"{type(self).__name__}({args})"


class HttpClient(AbstractAsyncContextManager):
    @override
    async def __aenter__(self) -> Self:
        return self

    @override
    async def __aexit__(self, *args) -> None:
        await self.close()

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def get(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...

    @abstractmethod
    async def head(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...

    @abstractmethod
    async def post(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        data: Any | None = None,
        json: Any | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...

    @abstractmethod
    async def put(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        data: Any | None = None,
        json: Any | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...

    @abstractmethod
    async def delete(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        data: Any | None = None,
        json: Any | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...

    @abstractmethod
    async def options(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        data: Any | None = None,
        json: Any | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...

    @abstractmethod
    async def patch(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        data: Any | None = None,
        json: Any | None = None,
        cookies: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        **kwargs,
    ) -> Response: ...
