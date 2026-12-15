
import logging

import pytest
from logging.handlers import RotatingFileHandler

import app.logging_config as logging_config


@pytest.fixture
def temporary_log_directory(tmp_path, monkeypatch):
    logger_names = (
        "statzy.api_test",
        "statzy.dashboard",
        "statzy.database",
    )

    for logger_name in logger_names:
        logger = logging.getLogger(logger_name)

        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()

        logger.setLevel(logging.NOTSET)
        logger.propagate = True

    monkeypatch.setattr(logging_config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(
        logging_config,
        "LOG_FILE",
        tmp_path / "statzy.log"
    )

    yield tmp_path

    for logger_name in logger_names:
        logger = logging.getLogger(logger_name)

        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()

        logger.setLevel(logging.NOTSET)
        logger.propagate = True


def test_configure_logging_creates_file_and_console_handlers(
    temporary_log_directory
):
    logger = logging_config.configure_logging("api_test")

    assert len(logger.handlers) == 2
    assert any(
        isinstance(handler, RotatingFileHandler)
        for handler in logger.handlers
    )
    assert any(
        isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, RotatingFileHandler)
        for handler in logger.handlers
    )


@pytest.mark.parametrize(
    "service_name, expected_file",
    [
        ("api_test", "statzy-api_test.log"),
        ("dashboard", "statzy-dashboard.log"),
        ("database", "statzy-database.log"),
    ]
)
def test_configure_logging_writes_service_log(
    temporary_log_directory,
    service_name,
    expected_file
):
    logger = logging_config.configure_logging(service_name)

    logger.info("Service logging test")

    for handler in logger.handlers:
        handler.flush()

    log_file = temporary_log_directory / expected_file

    assert log_file.exists()
    assert "Service logging test" in log_file.read_text(
        encoding="utf-8"
    )


def test_logging_records_unexpected_exceptions(
    temporary_log_directory
):
    logger = logging_config.configure_logging("api_test")

    try:
        raise RuntimeError("Test unexpected failure")
    except RuntimeError:
        logger.exception("Unexpected error during test")

    for handler in logger.handlers:
        handler.flush()

    log_content = (
        temporary_log_directory / "statzy-api_test.log"
    ).read_text(encoding="utf-8")

    assert "Unexpected error during test" in log_content
    assert "RuntimeError: Test unexpected failure" in log_content


def test_invalid_log_level_defaults_to_info(
    temporary_log_directory,
    monkeypatch
):
    monkeypatch.setenv("STATZY_LOG_LEVEL", "INVALID_LEVEL")

    logger = logging_config.configure_logging("database")

    assert logger.level == logging.INFO
