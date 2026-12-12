"""Structured logging with structlog + request IDs."""

import os
import sys
import uuid
from contextvars import ContextVar

import structlog

# Context variable for request ID (thread-safe, async-safe)
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str:
    """Get current request ID, generate if not set."""
    rid = request_id_var.get()
    if rid is None:
        rid = uuid.uuid4().hex[:12]
        request_id_var.set(rid)
    return rid


def set_request_id(rid: str | None = None) -> str:
    """Set request ID for current context."""
    if rid is None:
        rid = uuid.uuid4().hex[:12]
    request_id_var.set(rid)
    return rid


def clear_request_id() -> None:
    """Clear request ID from current context."""
    request_id_var.set(None)


def add_request_id(logger, method_name, event_dict):
    """Processor to add request ID to all log entries."""
    rid = request_id_var.get()
    if rid:
        event_dict["request_id"] = rid
    return event_dict


def configure_logging(
    level: str = "INFO",
    json_output: bool = False,
    log_file: str | None = None,
) -> None:
    """Configure structlog with processors."""
    import logging

    log_level = getattr(logging, level.upper(), logging.INFO)

    shared_processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        add_request_id,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if json_output:
        shared_processors.append(structlog.processors.JSONRenderer())
    else:
        shared_processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=shared_processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(logging.Formatter("%(message)s"))
        logging.getLogger().addHandler(file_handler)

    # Reduce noise from libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get structured logger instance."""
    return structlog.get_logger(name)


# Convenience: request ID middleware helper for Flask
def flask_request_id_middleware(app):
    """Flask middleware to set request ID per request."""

    @app.before_request
    def _set_request_id():
        # Use incoming header or generate new
        from flask import request, g
        rid = request.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
        g.request_id = rid
        request_id_var.set(rid)

    @app.after_request
    def _add_request_id_header(response):
        from flask import g
        rid = getattr(g, "request_id", None)
        if rid:
            response.headers["X-Request-ID"] = rid
        return response