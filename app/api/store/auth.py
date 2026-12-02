"""
PhantomShield storefront authentication APIs.

Auth links identity to the active session.
Routing authority remains server-side in SessionState.
"""

import secrets

from fastapi import APIRouter, Body, HTTPException, Request, Response
from pydantic import EmailStr

from app.core.auth import create_identity_token, hash_password, verify_password
from app.db.mongo.repo import DuplicateUserError, create_user, get_user_by_email
from app.forensics.tracker import track_event
from app.session.manager import SessionManager
from app.session.constants import (
    COOKIE_AUTH_TOKEN,
    COOKIE_HTTPONLY,
    COOKIE_PATH,
    COOKIE_SAMESITE,
    COOKIE_SESSION_ID,
    SESSION_MAX_AGE_SECONDS,
)
from app.session.store import session_store
from app.stores import (
    decoy_cart_store,
    decoy_order_store,
    decoy_wishlist_store,
    real_cart_store,
    real_order_store,
    real_wishlist_store,
)

router = APIRouter(prefix="/api/auth", tags=["store-auth"])


def _set_identity_cookies(response: Response, *, session_id: str, token: str) -> None:
    response.set_cookie(
        key=COOKIE_SESSION_ID,
        value=session_id,
        httponly=COOKIE_HTTPONLY,
        samesite=COOKIE_SAMESITE,
        max_age=SESSION_MAX_AGE_SECONDS,
        path=COOKIE_PATH,
    )
    response.set_cookie(
        key=COOKIE_AUTH_TOKEN,
        value=token,
        httponly=COOKIE_HTTPONLY,
        samesite=COOKIE_SAMESITE,
        max_age=SESSION_MAX_AGE_SECONDS,
        path=COOKIE_PATH,
    )


def _migrate_session_state(*, old_session_id: str, new_session_id: str, routing_state: str) -> None:
    """
    Preserve guest cart/wishlist/order state across session_id rotation on login.
    """
    if routing_state == "DECOY":
        decoy_cart_store.rebind_session(old_session_id, new_session_id)
        decoy_wishlist_store.rebind_session(old_session_id, new_session_id)
        decoy_order_store.rebind_session(old_session_id, new_session_id)

        # Seamlessly migrate pre-login guest items from real stores into decoy stores
        for item in real_cart_store.get_items(old_session_id):
            decoy_cart_store.add_or_increment(new_session_id, item.product_id, item.quantity)
        real_cart_store.clear(old_session_id)

        for item in real_wishlist_store.get_items(old_session_id):
            decoy_wishlist_store.add_item(new_session_id, item.product_id)
        real_wishlist_store.clear(old_session_id)

        for order in real_order_store.get_orders(old_session_id):
            decoy_order_store.add_order(new_session_id, order)
        return

    real_cart_store.rebind_session(old_session_id, new_session_id)
    real_wishlist_store.rebind_session(old_session_id, new_session_id)
    real_order_store.rebind_session(old_session_id, new_session_id)


@router.post("/signup")
async def signup(
    request: Request,
    name: str = Body(...),
    email: EmailStr = Body(...),
    password: str = Body(...),
):
    session = request.state.session
    is_decoy = session.routing_state == "DECOY"

    track_event(
        request,
        "signup_attempt",
        {
            "name": name,
            "email": email,
            "password_length": len(password),
            "is_decoy": is_decoy,
        },
    )

    if is_decoy:
        # Decoy auth always succeeds and never touches real user DB.
        return {"status": "success", "message": "User registered successfully"}

    try:
        user = get_user_by_email(email)
        if user:
            raise HTTPException(status_code=400, detail="User already exists")

        try:
            hashed_password = hash_password(password)
        except ValueError as exc:
            track_event(
                request,
                "signup_validation_failed",
                {"reason": str(exc)},
            )
            raise HTTPException(
                status_code=400,
                detail="Password is invalid. Use a shorter password and try again.",
            ) from exc

        create_user(name=name, email=email, hashed_password=hashed_password)
        return {"status": "success", "message": "User registered successfully"}
    except DuplicateUserError:
        raise HTTPException(status_code=400, detail="User already exists")
    except HTTPException:
        raise
    except Exception as exc:
        track_event(request, "signup_error", {"error": str(exc)})
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@router.post("/login")
async def login(
    request: Request,
    response: Response,
    email: EmailStr = Body(...),
    password: str = Body(...),
):
    session = request.state.session
    # Guest sessions accumulate risk while browsing. Login is the point where
    # that risk is converted into a routing decision.
    SessionManager(session).evaluate_routing()
    # Persist the evaluated route before session rotation so the rotated
    # session inherits the latest REAL/DECOY decision.
    session_store.save_session(session)
    is_decoy = session.routing_state == "DECOY"

    track_event(request, "login_attempt", {"email": email, "is_decoy": is_decoy})

    if is_decoy:
        fake_user_id = f"fake_{secrets.token_urlsafe(8)}"
        old_session_id = session.session_id

        # Rotate session_id on login as a fixation mitigation requirement.
        new_session = session_store.rotate_session(session.session_id)
        _migrate_session_state(
            old_session_id=old_session_id,
            new_session_id=new_session.session_id,
            routing_state=session.routing_state,
        )
        new_session.user_id = fake_user_id
        new_session.user_name = email.split("@")[0].capitalize()
        request.state.session = new_session

        token = create_identity_token(
            user_id=fake_user_id,
            session_id=new_session.session_id,
        )
        _set_identity_cookies(
            response,
            session_id=new_session.session_id,
            token=token,
        )

        return {
            "status": "success",
            "user": {
                "id": fake_user_id,
                "name": new_session.user_name,
                "email": email,
            },
        }

    user = get_user_by_email(email)
    if not user or not verify_password(password, user["hashed_password"]):
        track_event(request, "login_failed", {"email": email})
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_id = str(user["_id"])
    user_name = user["name"]
    old_session_id = session.session_id

    # Rotate first, then mint JWT with the rotated session_id.
    new_session = session_store.rotate_session(session.session_id)
    _migrate_session_state(
        old_session_id=old_session_id,
        new_session_id=new_session.session_id,
        routing_state=session.routing_state,
    )
    new_session.user_id = user_id
    new_session.user_name = user_name
    request.state.session = new_session

    token = create_identity_token(
        user_id=user_id,
        session_id=new_session.session_id,
    )
    _set_identity_cookies(
        response,
        session_id=new_session.session_id,
        token=token,
    )

    track_event(request, "login_success", {"user_id": user_id})

    return {
        "status": "success",
        "user": {"id": user_id, "name": user_name, "email": email},
    }


@router.get("/me")
async def get_me(request: Request):
    session = request.state.session
    return {
        "session_id": session.session_id,
        "user": (
            {
                "id": session.user_id,
                "name": session.user_name,
            }
            if session.user_id
            else None
        ),
        "is_authenticated": session.user_id is not None,
    }


@router.post("/step-up-recovery")
async def step_up_recovery(
    request: Request,
    response: Response,
    email: EmailStr = Body(...),
    password: str = Body(...),
):
    """
    Self-healing recovery endpoint for legitimate users mistakenly escalated to DECOY.
    Verifies authentic credentials against real customer storage, clears decoy lock,
    resets risk to low, and rotates session back to REAL production state.
    """
    session = getattr(request.state, "session", None)
    if not session:
        raise HTTPException(status_code=400, detail="No active session found.")

    from app.db.mongo.repo import get_user_by_email
    from app.core.auth import verify_password
    user = get_user_by_email(email)
    if not user or not verify_password(password, user["hashed_password"]):
        track_event(request, "step_up_recovery_failed", {"email": email})
        raise HTTPException(status_code=401, detail="Invalid credentials for recovery.")

    old_session_id = session.session_id
    new_session = session_store.rotate_session(old_session_id)

    # De-escalate and restore to production
    new_session.routing_state = "REAL"
    new_session.risk_score = 0.05
    new_session.flags.clear()
    new_session.flags["recovered_via_step_up"] = True
    new_session.user_id = str(user.get("id") or user.get("_id"))
    new_session.user_name = user.get("name", email.split("@")[0].capitalize())

    session_store.save_session(new_session)
    request.state.session = new_session

    token = create_identity_token(user_id=new_session.user_id, session_id=new_session.session_id)
    _set_identity_cookies(response, session_id=new_session.session_id, token=token)

    track_event(request, "step_up_recovery_success", {"user_id": new_session.user_id})

    return {
        "status": "success",
        "message": "Identity verified. Session restored to production.",
        "user": {"id": new_session.user_id, "name": new_session.user_name, "email": email},
    }


@router.post("/logout")
async def logout(request: Request, response: Response):
    session = request.state.session
    track_event(request, "logout", {"user_id": session.user_id})

    session_store.delete_session(session.session_id)
    request.state.session_deleted = True

    session.user_id = None
    session.user_name = None

    response.delete_cookie(COOKIE_AUTH_TOKEN, path=COOKIE_PATH)
    response.delete_cookie(COOKIE_SESSION_ID, path=COOKIE_PATH)
    return {"status": "success"}
