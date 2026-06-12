import logging
import sys
import uuid
from contextvars import ContextVar

from starlette.datastructures import Headers, MutableHeaders

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(logging.INFO)


class RequestIdMiddleware:
    """Pure ASGI middleware.

    Implemented at the ASGI level (not BaseHTTPMiddleware) because
    BaseHTTPMiddleware buffers response bodies, which breaks/streams-blocks
    StreamingResponse (our SSE endpoint).
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        rid = headers.get("x-request-id") or uuid.uuid4().hex
        token = request_id_ctx.set(rid)
        logging.getLogger("giftwell.request").info(
            "%s %s", scope.get("method"), scope.get("path")
        )

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["x-request-id"] = rid
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            request_id_ctx.reset(token)
