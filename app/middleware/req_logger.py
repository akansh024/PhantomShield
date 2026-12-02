import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class RequestLoggerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        response = await call_next(request)

        process_time = round(time.time() - start_time, 4)

        ip = request.client.host if request.client else "unknown"
        method = request.method
        path = request.url.path
        status_code = response.status_code
        session = getattr(request.state, "session", None)
        mode = getattr(session, "routing_state", None)
        risk = getattr(session, "risk_score", None)

        extras = []
        if mode:
            extras.append(f"mode={mode}")
        if risk is not None:
            extras.append(f"risk={risk:.2f}")
        suffix = f" | {' | '.join(extras)}" if extras else ""

        print(f"[REQ] {ip} | {method} {path} | {status_code} | {process_time}s{suffix}")

        return response
