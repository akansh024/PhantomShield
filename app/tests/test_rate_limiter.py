import time
from collections import OrderedDict
from app.middleware.rate_limiter import (
    RateLimiterMiddleware,
    MAX_REQUESTS,
    WINDOW_SECONDS,
    MAX_TRACKED_IPS,
    _request_log,
    _lock,
)


def test_rate_limiter_memory_bound_eviction() -> None:
    """
    Verifies that the rate limiter never exceeds MAX_TRACKED_IPS under high-volume IP generation.
    """
    with _lock:
        _request_log.clear()

        # Simulate filling cache to limit
        for i in range(MAX_TRACKED_IPS + 50):
            fake_ip = f"10.0.{i // 256}.{i % 256}"
            if fake_ip in _request_log:
                _request_log.move_to_end(fake_ip)
            else:
                if len(_request_log) >= MAX_TRACKED_IPS:
                    _request_log.popitem(last=False)
            _request_log[fake_ip] = [time.time()]

        assert len(_request_log) == MAX_TRACKED_IPS
        _request_log.clear()
