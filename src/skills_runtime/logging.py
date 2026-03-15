"""skills_runtime namespace logger and optional configuration."""

import logging

logger = logging.getLogger("skills_runtime")


def configure_logging(level: int = logging.INFO) -> None:
    """Configure the skills_runtime logger (handler + level)."""
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(level)
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)


__all__ = ["logger", "configure_logging", "logging"]
