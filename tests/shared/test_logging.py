import logging
from shared.logging.structured import get_logger, configure_logging


def test_get_logger_returns_bound_logger():
    configure_logging(level="DEBUG")
    logger = get_logger("test.module")
    assert logger is not None


def test_logger_has_bind_method():
    configure_logging(level="DEBUG")
    logger = get_logger("test.module")
    bound = logger.bind(agent="keyword_researcher", run_id="abc123")
    assert bound is not None


def test_configure_logging_sets_json_renderer_in_production(capsys):
    configure_logging(level="INFO", json_logs=True)
    logger = get_logger("test")
    logger.info("test event", key="value")
    captured = capsys.readouterr()
    assert captured.out.strip().startswith("{")
