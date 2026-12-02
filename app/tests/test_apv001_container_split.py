import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import get_settings
from app.gateway.proxy import get_target_upstream_url
from app.repositories.factory import (
    get_product_repo,
    get_cart_repo,
    get_order_repo,
    get_wishlist_repo,
)
from app.repositories.real.product_repo import RealProductRepository
from app.repositories.decoy.product_repo import DecoyProductRepository
from app.repositories.real.cart_repo import RealCartRepository
from app.repositories.decoy.cart_repo import DecoyCartRepository
from app.repositories.real.order_repo import RealOrderRepository
from app.repositories.decoy.order_repo import DecoyOrderRepository
from app.repositories.real.wishlist_repo import RealWishlistRepository
from app.repositories.decoy.wishlist_repo import DecoyWishlistRepository
from app.session.models import SessionState


def test_apv001_real_backend_role_isolation(monkeypatch) -> None:
    """
    Validates that when PHANTOM_SERVICE_ROLE=real, repository factory is strictly
    locked to Real repositories, guaranteeing zero access to MongoDB or Decoy code.
    """
    monkeypatch.setenv("PHANTOM_SERVICE_ROLE", "real")

    # Even if session claimed to be DECOY, real-backend only returns Real repositories
    decoy_session = SessionState(session_id="s_test", routing_state="DECOY")

    assert isinstance(get_product_repo(decoy_session), RealProductRepository)
    assert isinstance(get_cart_repo(decoy_session), RealCartRepository)
    assert isinstance(get_order_repo(decoy_session), RealOrderRepository)
    assert isinstance(get_wishlist_repo(decoy_session), RealWishlistRepository)


def test_apv001_decoy_backend_role_isolation(monkeypatch) -> None:
    """
    Validates that when PHANTOM_SERVICE_ROLE=decoy, repository factory is strictly
    locked to Decoy repositories, guaranteeing zero access to PostgreSQL.
    """
    monkeypatch.setenv("PHANTOM_SERVICE_ROLE", "decoy")

    real_session = SessionState(session_id="s_test2", routing_state="REAL")

    assert isinstance(get_product_repo(real_session), DecoyProductRepository)
    assert isinstance(get_cart_repo(real_session), DecoyCartRepository)
    assert isinstance(get_order_repo(real_session), DecoyOrderRepository)
    assert isinstance(get_wishlist_repo(real_session), DecoyWishlistRepository)


def test_apv001_gateway_target_upstream_routing(monkeypatch) -> None:
    """
    Validates that the Ingress Gateway accurately computes upstream destinations:
    - REAL traffic -> real-backend container
    - DECOY traffic -> decoy-backend container
    """
    monkeypatch.setenv("REAL_BACKEND_URL", "http://real-backend:8000")
    monkeypatch.setenv("DECOY_BACKEND_URL", "http://decoy-backend:8000")

    real_url = get_target_upstream_url("REAL", "api/store/products")
    assert real_url == "http://real-backend:8000/api/store/products"

    decoy_url = get_target_upstream_url("DECOY", "api/store/products")
    assert decoy_url == "http://decoy-backend:8000/api/store/products"


def test_apv001_status_reports_container_split_architecture(monkeypatch) -> None:
    """
    Validates that /status endpoint correctly identifies container split architecture.
    """
    monkeypatch.setenv("PHANTOM_SERVICE_ROLE", "gateway")
    with TestClient(app) as client:
        res = client.get("/status")
        assert res.status_code == 200
        data = res.json()
        assert data["service_role"] == "gateway"
        assert "APV-001 (Physical Container Split)" in data["isolation_architecture"]
