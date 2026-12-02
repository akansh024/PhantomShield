"""
PhantomShield - Machine Learning Risk Adapter.

Connects the trained behavioral anomaly/classification model to real-time session evaluation.
Provides graceful fallbacks so scoring never crashes the request pipeline.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

import numpy as np

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "phantomshield_model.pkl"
FALLBACK_MODEL_PATH = PROJECT_ROOT / "models" / "phantomshield_lr.pkl"
DEFAULT_SCHEMA_PATH = PROJECT_ROOT / "scripts" / "ml" / "feature_schema.json"


class MLRiskAdapter:
    """
    Evaluates behavioral features using a trained Scikit-Learn pipeline.
    """

    MODEL_VERSION = "v2.1.0-HistGradientBoosting"

    def __init__(
        self,
        model_path: Optional[Path] = None,
        schema_path: Optional[Path] = None,
    ) -> None:
        self.model_path = model_path or DEFAULT_MODEL_PATH
        self.schema_path = schema_path or DEFAULT_SCHEMA_PATH
        self.model: Any = None
        self.feature_order: list[str] = []
        self._is_loaded = False
        self.model_version = self.MODEL_VERSION
        self._load_model()

    def _load_model(self) -> None:
        try:
            target_path = self.model_path
            if not target_path.exists():
                if FALLBACK_MODEL_PATH.exists():
                    target_path = FALLBACK_MODEL_PATH
                else:
                    logger.warning("ML model not found at %s. ML scoring will use fallback heuristic.", self.model_path)
                    return

            if not self.schema_path.exists():
                logger.warning("Feature schema not found at %s. ML scoring will use fallback heuristic.", self.schema_path)
                return

            import joblib
            self.model = joblib.load(target_path)

            with open(self.schema_path, "r", encoding="utf-8") as f:
                self.feature_order = json.load(f).get("features", [])

            self._is_loaded = True
            logger.info("Successfully loaded PhantomShield ML model from %s", target_path)
        except Exception as exc:
            logger.error("Failed to load ML model: %s", exc)
            self._is_loaded = False

    def map_session_features(
        self,
        features: dict[str, float],
        snapshot: Optional[dict[str, Any]] = None,
        canary_hits: int = 0,
    ) -> dict[str, float]:
        """
        Maps runtime behavioral features to the 15-feature schema expected by the ML model.
        """
        snap = snapshot or {}
        total_reqs = float(features.get("total_requests", snap.get("total_requests", 0)))
        rps = float(features.get("requests_per_second", 0.0))
        duration = float(features.get("session_duration", 0.0))
        error_rate = float(features.get("error_rate", 0.0))
        sensitive_ratio = float(features.get("sensitive_ratio", 0.0))
        route_diversity = float(features.get("route_diversity", 0.0))
        interval_var = float(features.get("interval_variance", 0.0))

        unique_routes = float(snap.get("unique_route_count", 1))
        sensitive_hits = float(snap.get("sensitive_route_hits", 0))

        # Rapid navigation score: high RPS and short session
        rapid_navigation = min(1.0, rps / 12.0)

        # UI to API ratio approximation (e-commerce usually 1:4)
        ui_to_api = 0.4 if rps > 5 else 1.2

        # Repeated endpoint hits: total requests minus unique routes
        repeated_hits = max(0.0, total_reqs - unique_routes)

        # Abnormal burst
        burst = total_reqs if rps > 15.0 else 0.0

        # Session entropy estimate
        entropy = 1.0 if route_diversity > 0.7 else 2.5

        return {
            "avg_requests_per_min": rps * 60.0,
            "request_interval_variance": interval_var,
            "session_duration_sec": max(1.0, duration),
            "pages_visited_count": max(1.0, unique_routes),
            "api_calls_count": max(1.0, total_reqs),
            "ui_to_api_ratio": ui_to_api,
            "sensitive_endpoint_hits": sensitive_hits,
            "api_404_rate": min(1.0, error_rate * 0.7),
            "api_403_rate": min(1.0, error_rate * 0.3),
            "rapid_navigation_score": rapid_navigation,
            "repeated_endpoint_hits": repeated_hits,
            "canary_trigger_count": float(canary_hits),
            "abnormal_request_burst": burst,
            "session_action_entropy": entropy,
            "endpoint_scan_score": min(1.0, route_diversity),
        }

    def compute_risk(
        self,
        features: dict[str, float],
        snapshot: Optional[dict[str, Any]] = None,
        canary_hits: int = 0,
    ) -> dict[str, Any]:
        """
        Takes raw features, maps to model vector, and returns ML risk assessment.
        """
        total_requests = features.get("total_requests", 0)
        # Don't penalize brand-new sessions before they perform 2+ actions
        if total_requests < 2:
            return {
                "risk_delta": 0.0,
                "attacker_probability": 0.0,
                "is_anomalous": False,
                "model_status": "insufficient_data",
            }

        mapped = self.map_session_features(features, snapshot=snapshot, canary_hits=canary_hits)

        if not self._is_loaded or not self.feature_order:
            # Fallback heuristic if model is not loaded
            prob = self._heuristic_fallback(mapped)
        else:
            try:
                import pandas as pd
                row = pd.DataFrame([{k: float(mapped.get(k, 0.0)) for k in self.feature_order}])
                prob = float(self.model.predict_proba(row)[0][1])
            except Exception:
                try:
                    vector = [float(mapped.get(k, 0.0)) for k in self.feature_order]
                    arr = np.array(vector).reshape(1, -1)
                    prob = float(self.model.predict_proba(arr)[0][1])
                except Exception as inner_e:
                    logger.error("ML inference error: %s, using fallback", inner_e)
                    prob = self._heuristic_fallback(mapped)

        # Tiered confidence: Low (<0.50), Probation (0.50-0.85), Quarantine (>=0.85)
        if prob >= 0.85:
            tier = "QUARANTINE"
        elif prob >= 0.50:
            tier = "PROBATION"
        else:
            tier = "LOW"

        # Scale delta: Sessions with > 65% attacker probability add up to 0.35 risk
        if prob > 0.65:
            delta = round((prob - 0.65) * 1.0, 4)  # 0.0 to 0.35
            delta = min(0.35, max(0.05, delta))
        else:
            delta = 0.0

        return {
            "risk_delta": delta,
            "attacker_probability": round(prob, 4),
            "confidence_tier": tier,
            "is_anomalous": prob > 0.70,
            "model_architecture": "HistGradientBoosting" if self._is_loaded else "heuristic_fallback",
            "model_version": self.model_version,
            "model_status": "active" if self._is_loaded else "fallback",
        }

    def calculate_feature_drift(self, observed_features: dict[str, float]) -> dict[str, Any]:
        """
        Assesses feature drift by comparing observed metrics against baseline bounds.
        Returns drift indicators per feature and an aggregate drift score.
        """
        baselines = {
            "avg_requests_per_min": {"mean": 45.0, "std": 35.0, "max_normal": 150.0},
            "rapid_navigation_score": {"mean": 0.25, "std": 0.20, "max_normal": 0.70},
            "api_404_rate": {"mean": 0.05, "std": 0.08, "max_normal": 0.25},
            "sensitive_endpoint_hits": {"mean": 0.10, "std": 0.30, "max_normal": 1.0},
        }
        drift_metrics: dict[str, Any] = {}
        drift_count = 0
        for feat, stats in baselines.items():
            val = float(observed_features.get(feat, 0.0))
            is_drifted = val > stats["max_normal"]
            if is_drifted:
                drift_count += 1
            drift_metrics[feat] = {
                "observed_value": round(val, 4),
                "expected_normal_max": stats["max_normal"],
                "drift_detected": is_drifted,
            }

        drift_ratio = round(drift_count / max(1, len(baselines)), 4)
        return {
            "model_version": self.model_version,
            "drift_score": drift_ratio,
            "requires_retraining": drift_ratio >= 0.50,
            "feature_details": drift_metrics,
        }

    def _heuristic_fallback(self, mapped: dict[str, float]) -> float:
        """Lightweight statistical anomaly fallback when ML model pickle is unavailable."""
        score = 0.1
        if mapped.get("avg_requests_per_min", 0) > 120:
            score += 0.3
        if mapped.get("request_interval_variance", 1.0) < 0.02:
            score += 0.2
        if mapped.get("sensitive_endpoint_hits", 0) > 2:
            score += 0.3
        if mapped.get("api_404_rate", 0) > 0.2:
            score += 0.2
        return min(0.99, score)


# Global singleton
ml_adapter = MLRiskAdapter()
