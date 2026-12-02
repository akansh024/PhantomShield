import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.session.constants import COOKIE_AUTH_TOKEN, COOKIE_SESSION_ID
from app.session.store import session_store
from app.db.mongo.repo import get_user_by_email, create_user
from app.core.auth import hash_password


@pytest.fixture(autouse=True)
def clean_sessions():
    coll = session_store._get_collection()
    if coll is not None:
        coll.delete_many({})
    yield
    if coll is not None:
        coll.delete_many({})


def test_step_up_recovery_restores_decoy_session_to_real() -> None:
    """
    Validates that a legitimate user falsely escalated to DECOY can prove their
    identity via step-up recovery, resetting risk and restoring REAL routing.
    """
    test_email = "recovery_customer@example.com"
    test_password = "SecurePassword123!"

    # Ensure user exists in customer repository
    existing = get_user_by_email(test_email)
    if not existing:
        create_user(
            name="Alice Customer",
            email=test_email,
            hashed_password=hash_password(test_password),
        )

    with TestClient(app) as client:
        # 1. Establish guest session
        res = client.get("/api/store/categories")
        assert res.status_code == 200
        sess_id = client.cookies.get(COOKIE_SESSION_ID)
        assert sess_id

        # 2. Artificially simulate attacker escalation to DECOY
        session = session_store.get_session(sess_id)
        assert session is not None
        session.routing_state = "DECOY"
        session.risk_score = 0.95
        session_store.save_session(session)

        # Confirm session is currently locked into DECOY
        reloaded = session_store.get_session(sess_id)
        assert reloaded.routing_state == "DECOY"

        # 3. Perform step-up recovery with valid credentials
        recovery_resp = client.post(
            "/api/auth/step-up-recovery",
            json={"email": test_email, "password": test_password},
        )
        assert recovery_resp.status_code == 200
        data = recovery_resp.json()
        assert data["status"] == "success"

        # 4. Verify new rotated session is REAL with clean risk
        new_sess_id = client.cookies.get(COOKIE_SESSION_ID)
        recovered_sess = session_store.get_session(new_sess_id)
        assert recovered_sess is not None
        assert recovered_sess.routing_state == "REAL"
        assert recovered_sess.risk_score == 0.05
        assert recovered_sess.flags.get("recovered_via_step_up") is True
