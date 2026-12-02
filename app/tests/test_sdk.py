import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from sdk import PhantomShieldMiddleware, TenantConfig, PhantomShieldClient


def test_sdk_middleware_injects_security_headers() -> None:
    test_app = FastAPI()
    tenant = TenantConfig(
        tenant_id="test-tenant",
        api_key="key_123",
        observation_mode=False,
        risk_threshold=0.75,
        canary_paths=["/canary/trap"],
    )
    test_app.add_middleware(PhantomShieldMiddleware, default_tenant=tenant)

    @test_app.get("/normal")
    def normal_route(request: Request):
        return {"mode": getattr(request.state, "phantom_mode", "UNKNOWN")}

    @test_app.get("/canary/trap")
    def trap_route(request: Request):
        return {"hit": True}

    with TestClient(test_app) as client:
        # First normal request
        resp1 = client.get("/normal", headers={"X-Session-ID": "test_s1"})
        assert resp1.status_code == 200
        assert resp1.headers.get("x-phantom-mode") == "REAL"

        # Hit canary tripwire
        resp2 = client.get("/canary/trap", headers={"X-Session-ID": "test_s1"})
        assert resp2.status_code == 200

        # Next normal request: escalated to DECOY
        resp3 = client.get("/normal", headers={"X-Session-ID": "test_s1"})
        assert resp3.status_code == 200
        assert resp3.headers.get("x-phantom-mode") == "DECOY"


def test_sdk_client_reporting() -> None:
    client = PhantomShieldClient(tenant_id="bank-corp")
    report = client.report_event("sess_888", "credential_stuffing_detected")
    assert report["status"] == "recorded"
    assert report["tenant_id"] == "bank-corp"

    risk = client.get_session_risk("sess_888")
    assert risk["status"] == "healthy"
