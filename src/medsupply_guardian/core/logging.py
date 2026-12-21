# This module will configure logging so logs are emitted as structured JSON

import logging
import sys
from typing import Final

import structlog

DEFAULT_LOG_LEVEL: Final[str] = "INFO"


def configure_logging(
    *,
    log_level: str = DEFAULT_LOG_LEVEL,
    service_name: str = "medsupply-guardian-api",
    environment: str = "local",
) -> None:
    """
    Configure standard-library and structured application logging.
    """
    normalized_level = log_level.upper()
    numeric_level = logging.getLevelNamesMapping().get(normalized_level)

    if not isinstance(numeric_level, int):
        message = f"Unsupported log level: {log_level}"
        raise ValueError(message)

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(numeric_level)

    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        service=service_name,
        environment=environment,
    )
