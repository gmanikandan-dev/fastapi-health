import hmac
import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from mcp_server.server import mcp


class ApiKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        expected_key = os.getenv("MCP_API_KEY", "")
        if not expected_key:
            return await call_next(request)

        authorization = request.headers.get("authorization", "")
        bearer_prefix = "Bearer "
        supplied_key = authorization[len(bearer_prefix) :] if authorization.startswith(bearer_prefix) else ""
        key_matches = bool(supplied_key) and hmac.compare_digest(supplied_key, expected_key)
        if not key_matches:
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


def create_http_app():
    app = mcp.streamable_http_app()
    app.add_middleware(ApiKeyMiddleware)
    return app


app = create_http_app()
