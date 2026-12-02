"""
PhantomShield - Physical Container Split Gateway Reverse Proxy (APV-001).

When running with PHANTOM_SERVICE_ROLE=gateway or with REAL_BACKEND_URL / DECOY_BACKEND_URL,
this module proxies requests dynamically to the isolated physical backend containers:
- Legitimate traffic (routing_state = "REAL") -> real-backend (PostgreSQL only)
- Suspicious traffic (routing_state = "DECOY") -> decoy-backend (MongoDB only)
"""

from __future__ import annotations

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Request, Response
from starlette.background import BackgroundTask

from app.core.config import get_settings

logger = logging.getLogger("phantomshield.gateway")

gateway_proxy_router = APIRouter()

# Hop-by-hop headers that must not be forwarded directly by a reverse proxy
_DISALLOWED_FORWARD_HEADERS = {
    "host",
    "content-length",
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}


def get_target_upstream_url(routing_state: str, path: str) -> str:
    settings = get_settings()
    if routing_state == "DECOY":
        base = settings.decoy_backend_url or "http://decoy-backend:8000"
    else:
        base = settings.real_backend_url or "http://real-backend:8000"
    clean_base = base.rstrip("/")
    clean_path = path.lstrip("/")
    return f"{clean_base}/{clean_path}"


async def forward_request_to_upstream(request: Request, path: str) -> Response:
    """
    Forwards an incoming HTTP request to the designated physical backend container
    based on the session's evaluated routing state.
    """
    session = getattr(request.state, "session", None)
    routing_state = session.routing_state if session else "REAL"
    upstream_url = get_target_upstream_url(routing_state, path)

    query_params = dict(request.query_params)
    body = await request.body()

    # Filter and construct forwarding headers
    forward_headers = {
        k: v for k, v in request.headers.items()
        if k.lower() not in _DISALLOWED_FORWARD_HEADERS
    }
    forward_headers["x-phantom-routed-to"] = routing_state
    if session:
        forward_headers["x-phantom-session-id"] = session.session_id

    client = httpx.AsyncClient(timeout=15.0)
    try:
        upstream_resp = await client.request(
            method=request.method,
            url=upstream_url,
            params=query_params,
            headers=forward_headers,
            content=body,
        )

        resp_headers = {
            k: v for k, v in upstream_resp.headers.items()
            if k.lower() not in _DISALLOWED_FORWARD_HEADERS
        }
        # Ingress header tagging
        resp_headers["x-phantom-mode"] = routing_state
        resp_headers["x-phantom-gateway"] = "APV-001"

        return Response(
            content=upstream_resp.content,
            status_code=upstream_resp.status_code,
            headers=resp_headers,
            background=BackgroundTask(client.aclose),
        )
    except Exception as exc:
        await client.aclose()
        logger.error("Gateway proxy to %s failed: %s", upstream_url, exc)
        return Response(
            content=f'{{"detail": "Upstream {routing_state} backend unreachable", "error": "{str(exc)}"}}',
            status_code=502,
            media_type="application/json",
            headers={"x-phantom-mode": routing_state},
        )


@gateway_proxy_router.api_route(
    "/api/store/{subpath:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"],
)
async def proxy_store_routes(request: Request, subpath: str) -> Response:
    return await forward_request_to_upstream(request, f"api/store/{subpath}")


@gateway_proxy_router.api_route(
    "/api/auth/{subpath:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"],
)
async def proxy_auth_routes(request: Request, subpath: str) -> Response:
    return await forward_request_to_upstream(request, f"api/auth/{subpath}")
