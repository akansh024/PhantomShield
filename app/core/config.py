import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'\"")

        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    jwt_secret: str
    admin_operator_id: str
    admin_passcode: str
    admin_operator_name: str
    admin_operator_role: str
    mongodb_uri: str
    mongodb_db_name: str
    mongodb_users_collection: str
    mongodb_forensic_collection: str
    mongodb_sessions_collection: str
    mongodb_cart_collection: str
    mongodb_wishlist_collection: str
    mongodb_orders_collection: str
    mongodb_timeout_ms: int
    environment: str = "development"
    telemetry_salt: str = "phantom-telemetry-privacy-salt-2026"
    observation_mode: bool = False
    phantom_service_role: str = "all"
    real_backend_url: str = ""
    decoy_backend_url: str = ""


def get_settings() -> Settings:
    # Re-load .env on access so dev servers don't hold stale settings
    # when .env is created/updated after process start.
    _load_env_file(PROJECT_ROOT / ".env")
    return Settings(
        jwt_secret=os.getenv("JWT_SECRET", "phantom-dev-secret-key-super-secure"),
        admin_operator_id=os.getenv("ADMIN_OPERATOR_ID", "phantom_07").strip(),
        admin_passcode=os.getenv("ADMIN_PASSCODE", "admin123").strip(),
        admin_operator_name=os.getenv("ADMIN_OPERATOR_NAME", "Phantom Commander").strip(),
        admin_operator_role=os.getenv("ADMIN_OPERATOR_ROLE", "Lead Analyst").strip(),
        mongodb_uri=os.getenv("MONGODB_URI", "").strip(),
        mongodb_db_name=os.getenv("MONGODB_DB_NAME", "phantomshield"),
        mongodb_users_collection=os.getenv("MONGODB_USERS_COLLECTION", "users"),
        mongodb_forensic_collection=os.getenv("MONGODB_FORENSIC_COLLECTION", "forensic_events"),
        mongodb_sessions_collection=os.getenv("MONGODB_SESSIONS_COLLECTION", "sessions"),
        mongodb_cart_collection=os.getenv("MONGODB_CART_COLLECTION", "cart_items"),
        mongodb_wishlist_collection=os.getenv("MONGODB_WISHLIST_COLLECTION", "wishlist_items"),
        mongodb_orders_collection=os.getenv("MONGODB_ORDERS_COLLECTION", "orders"),
        mongodb_timeout_ms=int(os.getenv("MONGODB_TIMEOUT_MS", "1000")),  # 1 second max
        environment=os.getenv("PHANTOM_ENV", os.getenv("ENVIRONMENT", "development")).lower().strip(),
        telemetry_salt=os.getenv("TELEMETRY_SALT", "phantom-telemetry-privacy-salt-2026"),
        observation_mode=os.getenv("OBSERVATION_MODE", "false").lower() in ("true", "1", "yes"),
        phantom_service_role=os.getenv("PHANTOM_SERVICE_ROLE", "all").lower().strip(),
        real_backend_url=os.getenv("REAL_BACKEND_URL", "").strip(),
        decoy_backend_url=os.getenv("DECOY_BACKEND_URL", "").strip(),
    )
