"""
PhantomShield Python SDK

Enterprise-grade cyber-deception and adaptive web application security middleware.
Can be integrated into any ASGI application (FastAPI, Starlette, Litestar, Django Channels).
"""

from sdk.config import SDKConfig, TenantConfig
from sdk.middleware import PhantomShieldMiddleware
from sdk.client import PhantomShieldClient

__all__ = [
    "PhantomShieldMiddleware",
    "PhantomShieldClient",
    "TenantConfig",
    "SDKConfig",
]

__version__ = "2.1.0"
