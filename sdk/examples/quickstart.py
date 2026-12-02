"""
PhantomShield SDK Quickstart Example.

Demonstrates how any third-party FastAPI application can integrate PhantomShield
in fewer than 15 lines of code.
"""

from fastapi import FastAPI, Request
from sdk import PhantomShieldMiddleware, TenantConfig

# 1. Initialize your application
app = FastAPI(title="Third-Party Banking/Store API")

# 2. Configure PhantomShield tenant policy
tenant = TenantConfig(
    tenant_id="acme-corp",
    api_key="ps_live_testkey_12345",
    name="ACME Corporation",
    observation_mode=False,
    risk_threshold=0.75,
    canary_paths=["/api/v1/internal/secrets", "/.env"],
)

# 3. Attach PhantomShield ASGI Middleware
app.add_middleware(PhantomShieldMiddleware, default_tenant=tenant)


# 4. Standard business routes remain completely unchanged
@app.get("/")
def home(request: Request):
    mode = getattr(request.state, "phantom_mode", "UNKNOWN")
    risk = getattr(request.state, "phantom_risk", 0.0)
    return {
        "message": "Welcome to ACME secure portal",
        "phantomshield_mode": mode,
        "phantomshield_risk": risk,
    }


@app.get("/items")
def list_items():
    return [{"id": 1, "name": "Secure Item Alpha"}, {"id": 2, "name": "Secure Item Beta"}]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)
