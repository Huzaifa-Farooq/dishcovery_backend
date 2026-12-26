import sys
import time
from contextlib import contextmanager
from pathlib import Path

from loguru import logger


CONSOLE_FORMAT = "<green>{time:HH:mm:ss}</green> | <level>{level:<7}</level> | <level>{message}</level>"
FILE_FORMAT = "{time:YYYY-MM-DD HH:mm:ss} | {level:<7} | {name}:{function}:{line} | {message}"


def setup_logging(log_dir: str | Path, verbose: bool = False) -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        level="DEBUG" if verbose else "INFO",
        diagnose=False,
    )
    logger.add(
        Path(log_dir) / "etl_{time:YYYYMMDD_HHmmss}.log",
        level="DEBUG",
        encoding="utf-8",
        diagnose=False,  # keep variable values out of tracebacks
    )


@contextmanager
def step(title: str, description: str):
    """Log the start, duration and any failure of one pipeline step."""
    logger.info("-" * 60)
    logger.info("STEP {}: {}", title, description)
    started = time.perf_counter()
    try:
        yield
    except Exception:
        logger.exception("FAILED at step {}", title)
        raise
    logger.success("Finished {} in {:.2f}s", title, time.perf_counter() - started)
