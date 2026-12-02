from collections import OrderedDict
from threading import Lock
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# Thread-safe bounded LRU request tracking per IP
MAX_REQUESTS = 300
WINDOW_SECONDS = 60
MAX_TRACKED_IPS = 10000

_request_log: OrderedDict[str, list[float]] = OrderedDict()
_lock = Lock()


class RateLimiterMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        ip = request.client.host if request.client else "unknown"
        now = time.time()

        with _lock:
            if ip in _request_log:
                _request_log.move_to_end(ip)
                timestamps = [t for t in _request_log[ip] if now - t < WINDOW_SECONDS]
            else:
                timestamps = []
                # Evict oldest inactive IP if capacity bound reached
                if len(_request_log) >= MAX_TRACKED_IPS:
                    _request_log.popitem(last=False)

            if len(timestamps) >= MAX_REQUESTS:
                _request_log[ip] = timestamps
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Try again later."},
                )

            timestamps.append(now)
            _request_log[ip] = timestamps

        return await call_next(request)
