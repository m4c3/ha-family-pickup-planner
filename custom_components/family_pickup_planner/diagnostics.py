"""Privacy-conscious, monotonic performance measurements."""
from contextlib import contextmanager
from time import perf_counter
import logging

_LOGGER = logging.getLogger(__name__)


@contextmanager
def measure(operation, *, slow=None, **counts):
    started = perf_counter()
    outcome = "ok"
    try:
        yield
    except BaseException:
        outcome = "failed"
        raise
    finally:
        elapsed = perf_counter() - started
        level = logging.WARNING if slow is not None and elapsed >= slow else logging.DEBUG
        _LOGGER.log(level, "[PERF] %s duration=%.3fs outcome=%s counts=%s", operation, elapsed, outcome, counts)
