"""
PhantomShield Standalone ASGI Middleware.

Framework-agnostic middleware that intercepts requests, tracks session risk,
detects canary tripwires, computes behavioral metrics, and transparently tags
or diverts suspicious traffic to decoy environments.
"""

from __future__ import annotations

import hmac
import hashlib
import json
import logging
import time
from collections import OrderedDict
from typing import Any, Callable, Optional

from starlette.datastructures import Headers, MutableHeaders
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Receive, Scope, Send

from sdk.config import SDKConfig, TenantConfig

logger = logging.getLogger("phantomshield.sdk")


class PhantomShieldMiddleware:
    """
    ASGI-compliant middleware that can be added to FastAPI, Starlette, Litestar, etc.
    """

    def __init__(
        self,
        app: ASGIApp,
        config: Optional[SDKConfig] = None,
        default_tenant: Optional[TenantConfig] = None,
    ) -> None:
        self.app = app
        self.config = config or SDKConfig()
        if default_tenant:
            self.config.tenants[default_tenant.tenant_id] = default_tenant
            self.config.default_tenant_id = default_tenant.tenant_id

        # Ephemeral session and IP state cache (LRU bounded)
        self._session_cache: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._max_sessions = 10000

    def _resolve_tenant_id(self, headers: Headers) -> str:
        if self.config.tenant_resolver:
            try:
                res = self.config.tenant_resolver(headers)
                if res:
                    return str(res)
            except Exception:
                pass

        return (
            headers.get("x-phantom-tenant-id")
            or headers.get("x-tenant-id")
            or self.config.default_tenant_id
        )

    def _get_or_create_session(self, session_id: str) -> dict[str, Any]:
        now = time.time()
        if session_id in self._session_cache:
            sess = self._session_cache.pop(session_id)
            self._session_cache[session_id] = sess
            sess["last_seen"] = now
            return sess

        # Evict oldest if full
        if len(self._session_cache) >= self._max_sessions:
            self._session_cache.popitem(last=False)

        new_sess = {
            "session_id": session_id,
            "created_at": now,
            "last_seen": now,
            "risk_score": 0.05,
            "routing_state": "REAL",
            "request_count": 0,
            "canary_hits": 0,
            "flags": {},
        }
        self._session_cache[session_id] = new_sess
        return new_sess

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        path = scope.get("path", "")
        method = scope.get("method", "GET")

        # Resolve tenant configuration
        tenant_id = self._resolve_tenant_id(headers)
        tenant = self.config.get_tenant(tenant_id)

        # Resolve or synthesize session identifier
        session_id = (
            headers.get("x-session-id")
            or headers.get("x-phantom-session")
            or f"anon_{scope.get('client', ('127.0.0.1', 0))[0]}"
        )
        session_data = self._get_or_create_session(session_id)
        session_data["request_count"] += 1

        # Evaluate canary tripwires
        is_canary = any(path.startswith(cp) for cp in tenant.canary_paths)
        if is_canary:
            session_data["canary_hits"] += 1
            session_data["risk_score"] = min(1.0, session_data["risk_score"] + 0.90)
            logger.warning(
                "Canary tripwire hit by session %s on path %s for tenant %s",
                session_id, path, tenant_id
            )

        # Evaluate high-frequency scraping/bursts
        elapsed = max(0.001, session_data["last_seen"] - session_data["created_at"])
        req_cadence = session_data["request_count"] / elapsed
        if req_cadence > 20.0 and session_data["request_count"] > 10:
            session_data["risk_score"] = min(1.0, session_data["risk_score"] + 0.25)

        # Check routing escalation
        current_risk = session_data["risk_score"]
        if not tenant.observation_mode:
            if current_risk >= tenant.risk_threshold and session_data["routing_state"] != "DECOY":
                session_data["routing_state"] = "DECOY"
                logger.info(
                    "Session %s escalated to DECOY honeynet (risk=%.2f, tenant=%s)",
                    session_id, current_risk, tenant_id
                )
        else:
            # Observation mode active: retain REAL
            session_data["routing_state"] = "REAL"

        # Attach telemetry and routing headers into ASGI scope state
        scope["state"] = scope.get("state", {})
        scope["state"]["phantom_risk"] = current_risk
        scope["state"]["phantom_mode"] = session_data["routing_state"]
        scope["state"]["phantom_tenant"] = tenant_id

        # Wrap send to inject security response headers
        async def send_wrapper(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                resp_headers = MutableHeaders(scope=message)
                resp_headers.append("x-phantom-mode", session_data["routing_state"])
                resp_headers.append("x-phantom-tenant", tenant_id)
            await send(message)

        await self.app(scope, receive, send_wrapper)
