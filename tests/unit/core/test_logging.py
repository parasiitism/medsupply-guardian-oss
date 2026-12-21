import logging

import pytest

from medsupply_guardian.core.logging import configure_logging


def test_configure_logging_sets_root_log_level() -> None:
    configure_logging(log_level="INFO")

    root_logger = logging.getLogger()

    assert root_logger.level == logging.INFO


def test_configure_logging_accepts_lowercase_level() -> None:
    configure_logging(log_level="debug")

    root_logger = logging.getLogger()

    assert root_logger.level == logging.DEBUG


def test_configure_logging_rejects_unsupported_level() -> None:
    with pytest.raises(
        ValueError,
        match="Unsupported log level: INVALID",
    ):
        configure_logging(log_level="INVALID")
