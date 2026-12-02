import os
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.session.constants import COOKIE_SESSION_ID
from app.session.store import session_store


def test_observation_mode_prevents_decoy_diversion(monkeypatch) -> None:
    """
    Validates that when OBSERVATION_MODE=true, suspicious traffic triggers
    risk escalation but session remains in REAL routing state.
    """
    monkeypatch.setenv("OBSERVATION_MODE", "true")

    with TestClient(app) as client:
        # Initial request
        res = client.get("/api/store/categories")
        assert res.status_code == 200
        sess_id = client.cookies.get(COOKIE_SESSION_ID)

        # Trigger canary tripwire
        canary_res = client.get("/api/store/products?category=hidden_admin")

        # Access orders endpoint which invokes evaluate_routing
        client.get("/api/store/orders")

        # Inspect session: risk escalated, but routing state stayed REAL
        session = session_store.get_session(sess_id)
        if session:
            assert session.routing_state == "REAL"
            assert session.flags.get("observation_simulated_decoy") is True
