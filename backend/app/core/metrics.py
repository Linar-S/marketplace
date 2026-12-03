"""Prometheus metrics.

Implemented with the low-level `prometheus_client` API instead of
`prometheus-fastapi-instrumentator`: that library reaches into Starlette router
internals and broke every request after a FastAPI upgrade. This middleware only
uses the standard ASGI interface, so it keeps working across FastAPI versions.
"""

import re
import time

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_PARAM_PART = re.compile(r"\{[^/]+\}")


def _route_path(scope: Scope) -> str:
    """Return the full templated path for metrics labels.

    FastAPI 0.162 exposes nested APIRoute objects through a lazy included
    router, so `scope["route"].path` can be relative ("/register" instead of
    "/api/v1/auth/register") or empty for an included router root. Recover the
    prefixes by matching the template against the actual request path; this
    keeps labels stable and avoids per-id time series.
    """
    route = scope.get("route")
    template = getattr(route, "path", None)
    actual = scope.get("path", "/")

    if template is None:
        return "unmatched"
    if template in ("", "/"):
        return actual

    pattern = "".join(
        "[^/]+" if _PARAM_PART.fullmatch(part) else re.escape(part)
        for part in re.split(r"(\{[^/]+\})", template)
    ) + "$"
    match = re.search(pattern, actual)
    if match is None:
        return template
    return f"{actual[:match.start()]}{template}"

REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of processed HTTP requests",
    ["method", "path", "status"],
)
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)
REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
)


class PrometheusMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") == "/metrics":
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET")
        status_code = 500
        started_at = time.perf_counter()
        REQUESTS_IN_PROGRESS.inc()

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            path = _route_path(scope)
            REQUESTS_TOTAL.labels(method, path, str(status_code)).inc()
            REQUEST_DURATION.labels(method, path).observe(time.perf_counter() - started_at)
            REQUESTS_IN_PROGRESS.dec()


def metrics_response() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
