"""A dependency-free platform health and observability service."""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from typing import Mapping


SERVICE_NAME = "platform-operations-api"
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "0.1.0")


class JsonFormatter(logging.Formatter):
    """Emit machine-readable logs for log pipelines and incident queries."""

    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {
                "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%SZ"),
                "level": record.levelname,
                "message": record.getMessage(),
                "service": SERVICE_NAME,
            }
        )


logger = logging.getLogger(SERVICE_NAME)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


class Metrics:
    """Thread-safe counters exposed in Prometheus text format."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._requests: dict[tuple[str, int], int] = {}
        self._started_at = time.monotonic()

    def record(self, path: str, status: int) -> None:
        with self._lock:
            key = (path, status)
            self._requests[key] = self._requests.get(key, 0) + 1

    def render(self) -> str:
        with self._lock:
            lines = [
                "# HELP platform_http_requests_total Requests handled by path and status.",
                "# TYPE platform_http_requests_total counter",
            ]
            for (path, status), count in sorted(self._requests.items()):
                lines.append(
                    'platform_http_requests_total{path="%s",status="%s"} %s'
                    % (path, status, count)
                )
            error_count = sum(count for (_, status), count in self._requests.items() if status >= 500)
            lines.extend(
                [
                    "# HELP platform_http_server_errors_total Requests completed with 5xx status.",
                    "# TYPE platform_http_server_errors_total counter",
                    f"platform_http_server_errors_total {error_count}",
                    "# HELP platform_process_uptime_seconds Process uptime in seconds.",
                    "# TYPE platform_process_uptime_seconds gauge",
                    f"platform_process_uptime_seconds {time.monotonic() - self._started_at:.3f}",
                ]
            )
            return "\n".join(lines) + "\n"


metrics = Metrics()


@dataclass(frozen=True)
class Response:
    status: int
    content_type: str
    body: bytes


def json_response(status: int, payload: Mapping[str, object]) -> Response:
    return Response(status, "application/json; charset=utf-8", json.dumps(payload).encode("utf-8"))


def is_ready(environ: Mapping[str, str] | None = None) -> bool:
    source = environ if environ is not None else os.environ
    return source.get("PLATFORM_READY", "true").lower() == "true"


def route(path: str, environ: Mapping[str, str] | None = None) -> Response:
    """Map supported routes to explicit response contracts."""

    if path == "/healthz":
        return json_response(HTTPStatus.OK, {"status": "healthy", "service": SERVICE_NAME})
    if path == "/readyz":
        ready = is_ready(environ)
        return json_response(
            HTTPStatus.OK if ready else HTTPStatus.SERVICE_UNAVAILABLE,
            {"status": "ready" if ready else "not_ready", "service": SERVICE_NAME},
        )
    if path == "/api/v1/platform/status":
        return json_response(
            HTTPStatus.OK,
            {
                "service": SERVICE_NAME,
                "version": SERVICE_VERSION,
                "capabilities": ["health_checks", "metrics", "structured_logs"],
            },
        )
    if path == "/metrics":
        return Response(HTTPStatus.OK, "text/plain; version=0.0.4; charset=utf-8", metrics.render().encode("utf-8"))
    return json_response(HTTPStatus.NOT_FOUND, {"error": "route_not_found", "path": path})


class PlatformRequestHandler(BaseHTTPRequestHandler):
    server_version = "PlatformOperationsAPI/0.1"

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler contract
        started = time.perf_counter()
        response = route(self.path)
        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(response.body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(response.body)
        metrics.record(self.path, response.status)
        logger.info(
            "request_complete path=%s status=%s duration_ms=%.2f",
            self.path,
            response.status,
            (time.perf_counter() - started) * 1000,
        )

    def log_message(self, format: str, *args: object) -> None:
        """Avoid duplicate non-structured logs from BaseHTTPRequestHandler."""


def main() -> None:
    port = int(os.getenv("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), PlatformRequestHandler)
    logger.info("service_started port=%s version=%s", port, SERVICE_VERSION)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("service_stopping")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
