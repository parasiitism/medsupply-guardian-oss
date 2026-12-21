from uuid import uuid4

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = structlog.get_logger(__name__)


class RequestIDMiddleware:
    """
    Assign a unique ID to every HTTP request.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message["headers"] = headers

            await send(message)

        tokens = structlog.contextvars.bind_contextvars(request_id=request_id)

        try:
            await self.app(scope, receive, send_with_request_id)

            logger.info("request_completed", method=scope["method"], path=scope["path"])
        finally:
            structlog.contextvars.reset_contextvars(**tokens)
