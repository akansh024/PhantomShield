"""
PhantomShield - Session routing middleware.

Continuously evaluates request risk and updates session routing_state.
The frontend remains mode-agnostic because routing lives server-side.
"""

from __future__ import annotations

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.behavior.collector import BehaviorCollector
from app.behavior.features import BehaviorFeatureExtractor
from app.behavior.rules import BehaviorRuleEngine
from app.canary.detector import detect_canary_hit
from app.canary.impact import apply_canary_impact
from app.core.config import get_settings
from app.forensics.tracker import track_event
from app.forensics.webhook import dispatch_canary_webhook_alert
from app.policy.engine import evaluate_policy
from app.risk.ml_adapter import ml_adapter
from app.risk.scorer import score_request_signals
from app.session.manager import SessionManager

_TRACKED_PREFIXES = ("/api", "/decoy", "/robots.txt")
_EXCLUDED_PREFIXES = ("/api/admin", "/api/dashboard")
_AUTH_ROUTING_DECISION_PATHS = ("/api/auth/login",)

_behavior_collector = BehaviorCollector()
_feature_extractor = BehaviorFeatureExtractor()
_rule_engine = BehaviorRuleEngine()


def _should_track_request(path: str) -> bool:
    return any(path.startswith(prefix) for prefix in _TRACKED_PREFIXES) and not any(
        path.startswith(prefix) for prefix in _EXCLUDED_PREFIXES
    )


def _should_apply_routing_now(request: Request) -> bool:
    session = getattr(request.state, "session", None)
    if session is None:
        return False

    if request.url.path in _AUTH_ROUTING_DECISION_PATHS:
        return False

    if session.routing_state == "DECOY":
        return True

    if session.user_id is not None or request.url.path.startswith("/api/store/orders"):
        return True

    return False


class SessionRoutingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[override]
        if not _should_track_request(request.url.path):
            return await call_next(request)

        session = getattr(request.state, "session", None)
        if session is None:
            return await call_next(request)

        session_manager = SessionManager(session)
        initial_route = session.routing_state
        initial_risk = round(session.risk_score, 4)
        risk_updates: list[dict] = []

        # Immediate request-level signals (applied before route handler).
        for signal in score_request_signals(request):
            session_manager.increase_risk(signal.delta, reason=signal.reason)
            risk_updates.append(
                {
                    "reason": signal.reason,
                    "delta": round(signal.delta, 4),
                    "details": signal.details,
                }
            )

        sensitive_prefixes = (
            "/api/internal", "/api/secrets", "/api/config",
            "/api/users/export", "/api/payment-history",
            "/hidden", "/backup", "/private", "/dev", "/staging", "/old-admin",
            "/admin"
        )
        path = request.url.path
        if any(path.startswith(p) for p in sensitive_prefixes) and not path.startswith("/api/admin"):
            session.flags["hit_sensitive_route"] = True

        canary = detect_canary_hit(
            request_path=request.url.path,
            query_params=dict(request.query_params),
        )
        if canary:
            session.flags["hit_sensitive_route"] = True
            before = session.risk_score
            apply_canary_impact(session_manager=session_manager, canary=canary)
            delta = round(max(session.risk_score - before, 0.0), 4)
            risk_updates.append(
                {
                    "reason": f"canary_{canary.name}",
                    "delta": delta,
                    "details": {"description": canary.description},
                }
            )
            track_event(
                request,
                "canary_triggered",
                {
                    "name": canary.name,
                    "description": canary.description,
                    "risk_delta": delta,
                },
            )
            dispatch_canary_webhook_alert(
                canary_name=canary.name,
                path=request.url.path,
                session_id=session.session_id,
                ip_address=getattr(request.client, "host", "127.0.0.1") if request.client else "127.0.0.1",
                risk_score=session.risk_score,
                details={"description": canary.description},
            )

        current_settings = get_settings()

        if _should_apply_routing_now(request):
            # Guest storefront sessions accumulate risk, but the first route
            # decision is deferred until login or an authenticated request.
            if current_settings.observation_mode:
                obs_decision = evaluate_policy(
                    risk_score=session.risk_score,
                    current_route=session.routing_state,
                    hit_sensitive_route=session.flags.get("hit_sensitive_route", False),
                )
                if obs_decision.route == "DECOY" and session.routing_state != "DECOY":
                    session.flags["observation_simulated_decoy"] = True
                    track_event(
                        request,
                        "observation_mode_diversion_suppressed",
                        {
                            "simulated_route": "DECOY",
                            "risk_score": round(session.risk_score, 4),
                            "reason": "observation_mode_active",
                        },
                    )
            else:
                session_manager.evaluate_routing()

        response = await call_next(request)

        # Collect behavior after response to include status/error signal.
        await _behavior_collector.collect_request(
            session_id=session.session_id,
            route=request.url.path,
            method=request.method,
            response_status=response.status_code,
            query_params=dict(request.query_params),
            user_agent=request.headers.get("user-agent"),
        )

        snapshot = await _behavior_collector.get_session_snapshot(session.session_id)
        features = _feature_extractor.extract(snapshot)
        rule_delta = _rule_engine.evaluate(features)
        if rule_delta > 0:
            session_manager.increase_risk(rule_delta, reason="behavior_rules")
            risk_updates.append(
                {
                    "reason": "behavior_rules",
                    "delta": round(rule_delta, 4),
                    "details": {
                        "requests_per_second": round(features.get("requests_per_second", 0.0), 4),
                        "error_rate": round(features.get("error_rate", 0.0), 4),
                        "sensitive_ratio": round(features.get("sensitive_ratio", 0.0), 4),
                        "route_diversity": round(features.get("route_diversity", 0.0), 4),
                    },
                }
            )

        # Evaluate ML behavioral model
        ml_result = ml_adapter.compute_risk(features, snapshot=snapshot)
        ml_delta = ml_result.get("risk_delta", 0.0)
        if ml_delta > 0:
            session_manager.increase_risk(ml_delta, reason="ml_anomaly")
            risk_updates.append(
                {
                    "reason": "ml_anomaly",
                    "delta": round(ml_delta, 4),
                    "details": {
                        "attacker_probability": ml_result.get("attacker_probability", 0.0),
                        "model_status": ml_result.get("model_status", "active"),
                    },
                }
            )

        if response.status_code in (401, 403):
            session_manager.increase_risk(0.08, reason="authz_failure")
            risk_updates.append(
                {
                    "reason": "authz_failure",
                    "delta": 0.08,
                    "details": {"status_code": response.status_code},
                }
            )

        if _should_apply_routing_now(request):
            if current_settings.observation_mode:
                obs_decision = evaluate_policy(
                    risk_score=session.risk_score,
                    current_route=session.routing_state,
                    hit_sensitive_route=session.flags.get("hit_sensitive_route", False),
                )
                if obs_decision.route == "DECOY" and session.routing_state != "DECOY":
                    session.flags["observation_simulated_decoy"] = True
            else:
                session_manager.evaluate_routing()

        final_route = session.routing_state
        final_risk = round(session.risk_score, 4)

        if risk_updates:
            track_event(
                request,
                "risk_evaluated",
                {
                    "from_risk": initial_risk,
                    "to_risk": final_risk,
                    "updates": risk_updates,
                },
            )

        if initial_route != final_route:
            track_event(
                request,
                "routing_state_changed",
                {
                    "from": initial_route,
                    "to": final_route,
                    "risk_score": final_risk,
                },
            )

        # Final request telemetry log as per requirements
        track_event(
            request,
            "request_processed",
            {
                "method": request.method,
                "status_code": response.status_code,
                "request_count": snapshot.get("total_requests", 0) if snapshot else 0,
            },
        )

        return response
