"""
PhantomShield SDK Configuration & Multi-Tenancy Models.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class TenantConfig:
    """
    Configuration profile for a specific enterprise tenant.
    """
    tenant_id: str
    api_key: str
    name: str = "Default Organization"
    observation_mode: bool = False
    risk_threshold: float = 0.75
    probation_threshold: float = 0.50
    canary_paths: list[str] = field(
        default_factory=lambda: [
            "/api/v1/internal/debug",
            "/api/v1/backup/dump",
            "/.env",
            "/actuator/env",
            "/wp-config.php",
        ]
    )
    webhook_url: Optional[str] = None
    rate_limit_per_minute: int = 120
    custom_rules: list[dict] = field(default_factory=list)


@dataclass
class SDKConfig:
    """
    Global configuration for PhantomShield SDK.
    """
    default_tenant_id: str = "default"
    tenants: dict[str, TenantConfig] = field(default_factory=dict)
    forensic_endpoint: Optional[str] = None
    enable_local_scoring: bool = True
    session_cookie_name: str = "phantom_session"
    tenant_resolver: Optional[Callable] = None

    def get_tenant(self, tenant_id: Optional[str]) -> TenantConfig:
        tid = tenant_id or self.default_tenant_id
        if tid in self.tenants:
            return self.tenants[tid]
        # Return fallback default tenant configuration
        return TenantConfig(
            tenant_id=tid,
            api_key="",
            name=f"Tenant-{tid}",
            observation_mode=False,
        )
