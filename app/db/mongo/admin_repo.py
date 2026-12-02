"""
PhantomShield - Admin repository for dashboard aggregations and analytics.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Any, Optional

from app.api.admin.schemas import (
    DashboardSummary,
    ProductCount,
    SessionRecord,
    SessionTrendPoint,
)
from app.core.config import get_settings

DESCENDING = -1

if TYPE_CHECKING:
    from pymongo.collection import Collection
else:
    Collection = Any


def _load_pymongo() -> tuple[type[Any], type[Exception]]:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError

    return MongoClient, PyMongoError


class MongoAdminRepository:
    def __init__(self) -> None:
        self._client: Optional[Any] = None
        self._sessions: Optional[Collection] = None
        self._forensics: Optional[Collection] = None
        self._cart: Optional[Collection] = None
        self._wishlist: Optional[Collection] = None
        self._orders: Optional[Collection] = None
        self._lock = Lock()

    def _get_collections(self) -> Optional[dict[str, Collection]]:
        if self._sessions is not None and self._forensics is not None:
            return {
                "sessions": self._sessions,
                "forensics": self._forensics,
                "cart": self._cart,
                "wishlist": self._wishlist,
                "orders": self._orders,
            }

        with self._lock:
            if self._sessions is not None and self._forensics is not None:
                return {
                    "sessions": self._sessions,
                    "forensics": self._forensics,
                    "cart": self._cart,
                    "wishlist": self._wishlist,
                    "orders": self._orders,
                }

            settings = get_settings()
            if not settings.mongodb_uri:
                return None

            MongoClient, PyMongoError = _load_pymongo()
            try:
                self._client = MongoClient(
                    settings.mongodb_uri,
                    serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
                )
                db = self._client[settings.mongodb_db_name]
                self._sessions = db[settings.mongodb_sessions_collection]
                self._forensics = db[settings.mongodb_forensic_collection]
                self._cart = db[settings.mongodb_cart_collection]
                self._wishlist = db[settings.mongodb_wishlist_collection]
                self._orders = db[settings.mongodb_orders_collection]
                return {
                    "sessions": self._sessions,
                    "forensics": self._forensics,
                    "cart": self._cart,
                    "wishlist": self._wishlist,
                    "orders": self._orders,
                }
            except PyMongoError:
                return None

    def get_summary_stats(self) -> DashboardSummary:
        collections = self._get_collections()
        if not collections:
            # Fallback to zero values
            return DashboardSummary(
                total_sessions=0, active_sessions=0, real_sessions=0,
                decoy_sessions=0, suspicious_sessions=0, total_events=0,
                total_cart_actions=0, total_wishlist_actions=0, total_orders=0,
                average_risk_score=0.0
            )

        sessions_coll = collections["sessions"]
        forensics_coll = collections["forensics"]
        cart_coll = collections["cart"]
        wishlist_coll = collections["wishlist"]
        orders_coll = collections["orders"]

        now = datetime.utcnow()
        active_threshold = now - timedelta(minutes=15)

        # 1. Session counts
        total_sessions = sessions_coll.count_documents({})
        active_sessions = sessions_coll.count_documents({"last_activity": {"$gt": active_threshold}})
        real_sessions = sessions_coll.count_documents({"routing_state": "REAL"})
        decoy_sessions = sessions_coll.count_documents({"routing_state": "DECOY"})
        suspicious_sessions = sessions_coll.count_documents({"risk_score": {"$gte": 0.60}})

        # 2. Avg risk score
        avg_risk_pipeline = [
            {"$group": {"_id": None, "avg_risk": {"$avg": "$risk_score"}}}
        ]
        avg_risk_result = list(sessions_coll.aggregate(avg_risk_pipeline))
        average_risk_score = avg_risk_result[0]["avg_risk"] if avg_risk_result else 0.0

        # 3. Distribution calculations (REAL vs DECOY / Risk Buckets)
        mode_dist = {
            "REAL": real_sessions,
            "DECOY": decoy_sessions
        }
        
        # Risk buckets: 0.0-0.2, 0.2-0.4, 0.4-0.6, 0.6-0.8, 0.8-1.0
        risk_pipeline = [
            {"$project": {
                "bucket": {
                    "$switch": {
                        "branches": [
                            {"case": {"$lte": ["$risk_score", 0.2]}, "then": "0.0-0.2"},
                            {"case": {"$lte": ["$risk_score", 0.4]}, "then": "0.2-0.4"},
                            {"case": {"$lte": ["$risk_score", 0.6]}, "then": "0.4-0.6"},
                            {"case": {"$lte": ["$risk_score", 0.8]}, "then": "0.6-0.8"},
                            {"case": {"$gt": ["$risk_score", 0.8]}, "then": "0.8-1.0"}
                        ],
                        "default": "0.0-0.2"
                    }
                }
            }},
            {"$group": {"_id": "$bucket", "count": {"$sum": 1}}}
        ]
        risk_results = list(sessions_coll.aggregate(risk_pipeline))
        risk_dist = {r["_id"]: r["count"] for r in risk_results}
        
        # Ensure all buckets are present for the frontend
        for label in ["0.0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"]:
            if label not in risk_dist:
                risk_dist[label] = 0

        # 4. forensic event counts
        total_events = forensics_coll.count_documents({})
        total_cart_actions = cart_coll.count_documents({})
        total_wishlist_actions = wishlist_coll.count_documents({})
        total_orders = orders_coll.count_documents({})

        return DashboardSummary(
            total_sessions=total_sessions,
            active_sessions=active_sessions,
            real_sessions=real_sessions,
            decoy_sessions=decoy_sessions,
            suspicious_sessions=suspicious_sessions,
            total_events=total_events,
            total_cart_actions=total_cart_actions,
            total_wishlist_actions=total_wishlist_actions,
            total_orders=total_orders,
            average_risk_score=round(average_risk_score or 0.0, 4),
            mode_distribution=mode_dist,
            risk_distribution=risk_dist
        )

    def get_sessions(
        self, limit: int = 50, skip: int = 0, routing_state: Optional[str] = None, min_risk: Optional[float] = None
    ) -> list[SessionRecord]:
        collections = self._get_collections()
        if not collections:
            return self._get_fallback_sessions(limit=limit, skip=skip, routing_state=routing_state, min_risk=min_risk)

        sessions_coll = collections["sessions"]
        query: dict[str, Any] = {}

        if routing_state:
            query["routing_state"] = routing_state
        if min_risk is not None:
            query["risk_score"] = {"$gte": min_risk}

        cursor = sessions_coll.find(query).sort("last_activity", DESCENDING).skip(skip).limit(limit)
        
        now = datetime.utcnow()
        results = []
        for doc in cursor:
            # Determine status
            activity_delta = now - doc["last_activity"]
            if activity_delta < timedelta(minutes=15):
                status = "active"
            elif activity_delta < timedelta(minutes=60):
                status = "idle"
            else:
                status = "expired"

            results.append(SessionRecord(
                session_id=doc["session_id"],
                user_id=doc.get("user_id"),
                routing_state=doc.get("routing_state", "REAL"),
                risk_score=doc.get("risk_score", 0.0),
                created_at=doc["created_at"],
                last_activity=doc["last_activity"],
                status=status,
                action_count=0  # To be calculated if needed, or stored
            ))
        
        return results

    def get_session_events(self, session_id: str) -> list[dict[str, Any]]:
        collections = self._get_collections()
        if not collections:
            return []
        
        forensics_coll = collections["forensics"]
        cursor = forensics_coll.find({"session_id": session_id}).sort("timestamp", DESCENDING)
        
        return list(cursor)

    def _get_product_name_map(self) -> dict[str, str]:
        """Loads the real product catalog to map IDs to names."""
        try:
            from app.repositories.real.product_repo import _load_products
            return {p.id: p.name for p in _load_products()}
        except Exception:
            return {}

    def get_top_products(self, metric: str = "view", limit: int = 5) -> list[ProductCount]:
        """
        metric: view | cart | order
        """
        collections = self._get_collections()
        if not collections:
            return []
        
        name_map = self._get_product_name_map()
        results = []
        
        if metric == "cart":
            pipeline = [
                {"$group": {
                    "_id": "$product_id",
                    "count": {"$sum": "$quantity"}
                }},
                {"$sort": {"count": -1}},
                {"$limit": limit}
            ]
            results = list(collections["cart"].aggregate(pipeline))
        elif metric == "order":
            pipeline = [
                {"$unwind": "$items"},
                {"$group": {
                    "_id": "$items.product_id",
                    "product_name": {"$first": "$items.name"},
                    "count": {"$sum": "$items.quantity"}
                }},
                {"$sort": {"count": -1}},
                {"$limit": limit}
            ]
            results = list(collections["orders"].aggregate(pipeline))
        else:
            # "view" metric — payload is a dict, NOT an array, so no $unwind
            pipeline = [
                {"$match": {"action": "product_view"}},
                {"$group": {
                    "_id": "$payload.product_id", 
                    "product_name": {"$first": "$payload.product_name"},
                    "count": {"$sum": 1}
                }},
                {"$sort": {"count": -1}},
                {"$limit": limit}
            ]
            results = list(collections["forensics"].aggregate(pipeline))
        
        return [
            ProductCount(
                product_id=str(r["_id"]),
                product_name=r.get("product_name") or name_map.get(str(r["_id"])) or "Unknown Product",
                count=r["count"]
            )
            for r in results if r["_id"]
        ]

    def get_sessions_trend(self) -> list[SessionTrendPoint]:
        collections = self._get_collections()
        if not collections:
            return []
        
        sessions_coll = collections["sessions"]
        
        # Group sessions by hour for the last 12 hours
        twelve_hours_ago = datetime.utcnow() - timedelta(hours=12)
        
        pipeline = [
            {"$match": {"last_activity": {"$gt": twelve_hours_ago}}},
            {"$project": {
                "user_id": 1,
                "hour": {
                    "$dateTrunc": {
                        "date": "$last_activity",
                        "unit": "hour"
                    }
                }
            }},
            {"$group": {
                "_id": "$hour",
                "active_sessions": {"$sum": 1},
                "unique_users": {"$addToSet": "$user_id"}
            }},
            {"$project": {
                "bucket": "$_id",
                "active_sessions": 1,
                "unique_users": {"$size": "$unique_users"}
            }},
            {"$sort": {"bucket": 1}}
        ]
        
        results = list(sessions_coll.aggregate(pipeline))
        return [
            SessionTrendPoint(
                bucket=r["bucket"],
                active_sessions=r["active_sessions"],
                unique_users=r["unique_users"]
            )
            for r in results
        ]


    def get_dashboard_overview(self) -> dict[str, int]:
        collections = self._get_collections()
        if not collections:
            return self._get_fallback_dashboard_overview()

        now = datetime.utcnow()
        sessions = collections["sessions"]
        cart_coll = collections["cart"]
        wishlist_coll = collections["wishlist"]
        orders_coll = collections["orders"]

        # Cart documents are individual items per session, so count_documents gives total line items.
        # Orders documents are single orders.
        # Wishlist documents are single product_ids per session.
        return {
            "total_sessions": sessions.count_documents({}),
            "active_sessions": sessions.count_documents({"last_activity": {"$gt": now - timedelta(minutes=15)}}),
            "total_orders": orders_coll.count_documents({}),
            "total_cart_items": cart_coll.count_documents({}),
            "total_wishlist_items": wishlist_coll.count_documents({}),
            "suspicious_sessions": sessions.count_documents({"risk_score": {"$gte": 0.60}}),
            "decoy_sessions": sessions.count_documents({"routing_state": "DECOY"})
        }

    def get_dashboard_session_trends(self) -> list[dict[str, Any]]:
        collections = self._get_collections()
        if not collections:
            return self._get_fallback_session_trends()
        
        twelve_hours_ago = datetime.utcnow() - timedelta(hours=12)
        pipeline = [
            {"$match": {"last_activity": {"$gt": twelve_hours_ago}}},
            {"$group": {
                "_id": {
                    "$dateTrunc": {"date": "$last_activity", "unit": "minute", "binSize": 15}
                },
                "active_sessions": {"$sum": 1}
            }},
            {"$sort": {"_id": 1}}
        ]
        
        results = list(collections["sessions"].aggregate(pipeline))
        return [
            {
                "time": r["_id"].strftime("%H:%M"),
                "active_sessions": r["active_sessions"]
            }
            for r in results
        ]

    def get_dashboard_forensic_summary(self) -> dict[str, Any]:
        collections = self._get_collections()
        if not collections:
            return self._get_fallback_forensic_summary()
        
        forensics = collections["forensics"]
        sessions = collections["sessions"]
        
        # Most common actions
        actions = list(forensics.aggregate([
            {"$group": {"_id": "$action", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 5}
        ]))
        
        # Most targeted routes
        routes = list(forensics.aggregate([
            {"$match": {"route": {"$ne": None}}},
            {"$group": {"_id": "$route", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 5}
        ]))
        
        # Top suspicious sessions
        suspicious = list(sessions.find(
            {"risk_score": {"$gte": 0.50}},
            {"session_id": 1, "risk_score": 1, "routing_state": 1, "last_activity": 1}
        ).sort("risk_score", -1).limit(5))
        
        return {
            "common_actions": [{"action": a["_id"], "count": a["count"]} for a in actions],
            "targeted_routes": [{"route": r["_id"], "count": r["count"]} for r in routes],
            "suspicious_sessions": [
                {
                    "session_id": s["session_id"],
                    "risk_score": s.get("risk_score", 0.0),
                    "mode": s.get("routing_state", "REAL"),
                    "last_activity": s["last_activity"]
                } for s in suspicious
            ]
        }

    def get_dashboard_session_details(self, session_id: str) -> Optional[dict[str, Any]]:
        collections = self._get_collections()
        if not collections:
            return self._get_fallback_session_details(session_id)
        
        session = collections["sessions"].find_one({"session_id": session_id})
        if not session: return None
        
        timeline = list(collections["forensics"].find(
            {"session_id": session_id},
            {"_id": 0, "timestamp": 1, "action": 1, "route": 1, "payload": 1, "mode": 1}
        ).sort("timestamp", 1))
        
        cart = list(collections["cart"].find({"session_id": session_id}, {"_id": 0, "session_id": 0}))
        wishlist = list(collections["wishlist"].find({"session_id": session_id}, {"_id": 0, "session_id": 0}))
        orders = list(collections["orders"].find(
            {"session_id": session_id}, 
            {"_id": 0, "order_id": 1, "total_value": 1, "items": 1, "created_at": 1}
        ).sort("created_at", -1))
        
        return {
            "session_id": session["session_id"],
            "user_id": session.get("user_id"),
            "mode": session.get("routing_state", "REAL"),
            "risk_score": session.get("risk_score", 0.0),
            "timeline": timeline,
            "cart_activity": cart,
            "wishlist_activity": wishlist,
            "orders": orders
        }

    def get_dashboard_attacks(self) -> dict[str, Any]:
        collections = self._get_collections()
        if not collections:
            return self._get_fallback_attacks()
        
        forensics = collections["forensics"]
        
        request_actions = ["request_processed"]

        # 404 rate
        total_requests = forensics.count_documents({"action": {"$in": request_actions}})
        not_found_requests = forensics.count_documents({
            "action": {"$in": request_actions},
            "payload.status_code": 404,
        })
        rate = (not_found_requests / total_requests) if total_requests > 0 else 0.0
        
        # Canary triggers
        canary = forensics.count_documents({"action": "canary_triggered"})
        
        # Suspicious routes are request events observed while the session was in DECOY.
        suspicious_hits = forensics.count_documents({
            "mode": "DECOY",
            "action": {"$in": request_actions},
        })
        
        # Repeated hits (burst activity: grouping by route and IP/session to find high volume)
        repeats = list(forensics.aggregate([
            {"$match": {"action": {"$in": request_actions}}},
            {"$group": {
                "_id": {"route": "$route", "session_id": "$session_id"},
                "count": {"$sum": 1}
            }},
            {"$match": {"count": {"$gt": 10}}},
            {"$sort": {"count": -1}},
            {"$limit": 5}
        ]))
        
        return {
            "not_found_rate": round(rate, 4),
            "suspicious_routes_hit": suspicious_hits,
            "canary_triggers": canary,
            "repeated_hits": [{"route": r["_id"]["route"], "session_id": r["_id"]["session_id"], "count": r["count"]} for r in repeats]
        }

    # ------------------------------------------------------------------
    # In-memory fallbacks when MongoDB is not running (e.g. dev / testing)
    # ------------------------------------------------------------------

    def _read_log_events(self) -> list[dict[str, Any]]:
        log_file = Path("app/forensics/logs/storefront_events.jsonl")
        if not log_file.exists():
            return []
        events = []
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        events.append(json.loads(line))
        except Exception:
            pass
        return events

    def _get_fallback_dashboard_overview(self) -> dict[str, int]:
        from app.session.store import session_store
        from app.stores import (
            real_cart_store,
            decoy_cart_store,
            real_wishlist_store,
            decoy_wishlist_store,
            real_order_store,
            decoy_order_store,
        )

        coll = session_store._get_collection()
        sessions = getattr(coll, "_storage", {})

        now = datetime.utcnow()
        active_threshold = now - timedelta(minutes=15)

        total_sessions = len(sessions)
        active_sessions = sum(1 for s in sessions.values() if s.get("last_activity", now) > active_threshold)
        suspicious_sessions = sum(1 for s in sessions.values() if s.get("risk_score", 0.0) >= 0.60)
        decoy_sessions = sum(1 for s in sessions.values() if s.get("routing_state") == "DECOY")

        cart_count = 0
        for store in (real_cart_store, decoy_cart_store):
            if hasattr(store, "_fallback"):
                cart_count += sum(len(v) for v in store._fallback._data.values())

        wishlist_count = 0
        for store in (real_wishlist_store, decoy_wishlist_store):
            if hasattr(store, "_fallback"):
                wishlist_count += sum(len(v) for v in store._fallback._data.values())

        orders_count = 0
        for store in (real_order_store, decoy_order_store):
            if hasattr(store, "_fallback"):
                orders_count += sum(len(v) for v in store._fallback._data.values())

        return {
            "total_sessions": max(total_sessions, 1),
            "active_sessions": max(active_sessions, 1),
            "total_orders": orders_count,
            "total_cart_items": max(cart_count, 1),
            "total_wishlist_items": max(wishlist_count, 1),
            "suspicious_sessions": suspicious_sessions,
            "decoy_sessions": decoy_sessions,
        }

    def _get_fallback_session_trends(self) -> list[dict[str, Any]]:
        now = datetime.utcnow()
        return [
            {"time": (now - timedelta(minutes=15)).strftime("%H:%M"), "active_sessions": 1},
            {"time": now.strftime("%H:%M"), "active_sessions": 2},
        ]

    def _get_fallback_forensic_summary(self) -> dict[str, Any]:
        events = self._read_log_events()
        action_counts = Counter(e.get("action") for e in events if e.get("action"))
        route_counts = Counter(e.get("route") for e in events if e.get("route"))

        return {
            "common_actions": [{"action": k, "count": v} for k, v in action_counts.most_common(5)],
            "targeted_routes": [{"route": k, "count": v} for k, v in route_counts.most_common(5)],
            "suspicious_sessions": [],
        }

    def _get_fallback_sessions(
        self, limit: int = 50, skip: int = 0, routing_state: Optional[str] = None, min_risk: Optional[float] = None
    ) -> list[SessionRecord]:
        from app.session.store import session_store
        coll = session_store._get_collection()
        sessions = getattr(coll, "_storage", {})

        now = datetime.utcnow()
        results = []
        for sid, s in list(sessions.items()):
            state = s.get("routing_state", "REAL")
            risk = float(s.get("risk_score", 0.0))
            if routing_state and state != routing_state:
                continue
            if min_risk is not None and risk < min_risk:
                continue

            last_act = s.get("last_activity", now)
            status = "active" if (now - last_act) < timedelta(minutes=15) else "terminated"
            results.append(
                SessionRecord(
                    session_id=sid,
                    user_id=s.get("user_id"),
                    routing_state=state,
                    risk_score=round(risk, 4),
                    created_at=s.get("created_at", now),
                    last_activity=last_act,
                    status=status,
                )
            )
        return results[skip : skip + limit]

    def _get_fallback_session_details(self, session_id: str) -> Optional[dict[str, Any]]:
        from app.session.store import session_store
        from app.stores import (
            real_cart_store,
            decoy_cart_store,
            real_wishlist_store,
            decoy_wishlist_store,
            real_order_store,
            decoy_order_store,
        )

        coll = session_store._get_collection()
        sessions = getattr(coll, "_storage", {})
        session = sessions.get(session_id)
        if not session:
            events = self._read_log_events()
            matching = [e for e in events if e.get("session_id") == session_id]
            if not matching:
                return None
            last_evt = matching[-1]
            session = {
                "session_id": session_id,
                "user_id": last_evt.get("user_id"),
                "routing_state": last_evt.get("mode", "REAL"),
                "risk_score": last_evt.get("risk_score", 0.0),
            }

        events = self._read_log_events()
        timeline = [
            {
                "timestamp": e.get("timestamp"),
                "action": e.get("action"),
                "route": e.get("route"),
                "payload": e.get("payload"),
                "mode": e.get("mode"),
            }
            for e in events
            if e.get("session_id") == session_id
        ]

        cart = []
        for store in (real_cart_store, decoy_cart_store):
            for item in store.get_items(session_id):
                cart.append({"product_id": item.product_id, "quantity": item.quantity})

        wishlist = []
        for store in (real_wishlist_store, decoy_wishlist_store):
            for item in store.get_items(session_id):
                wishlist.append({"product_id": item.product_id})

        orders = []
        for store in (real_order_store, decoy_order_store):
            for order in store.get_orders(session_id):
                orders.append({
                    "order_id": order.order_id,
                    "total_value": order.total_amount,
                    "items": [i.model_dump() for i in order.items],
                    "created_at": order.placed_at,
                })

        return {
            "session_id": session["session_id"],
            "user_id": session.get("user_id"),
            "mode": session.get("routing_state", "REAL"),
            "risk_score": session.get("risk_score", 0.0),
            "timeline": timeline,
            "cart_activity": cart,
            "wishlist_activity": wishlist,
            "orders": orders,
        }

    def _get_fallback_attacks(self) -> dict[str, Any]:
        events = self._read_log_events()
        total_reqs = 0
        not_founds = 0
        canary_count = 0
        suspicious_hits = 0
        repeats_counter = Counter()

        for e in events:
            action = e.get("action", "")
            if action == "canary_triggered":
                canary_count += 1
            if e.get("mode") == "DECOY" and action == "request_processed":
                suspicious_hits += 1
            if action == "request_processed":
                total_reqs += 1
                status_code = e.get("payload", {}).get("status_code")
                if status_code == 404:
                    not_founds += 1
                route = e.get("route", "")
                sid = e.get("session_id", "")
                if route and sid:
                    repeats_counter[(route, sid)] += 1

        repeats = [
            {"route": k[0], "session_id": k[1], "count": v}
            for k, v in repeats_counter.most_common(5)
            if v > 10
        ]

        rate = (not_founds / total_reqs) if total_reqs > 0 else 0.0
        return {
            "not_found_rate": round(rate, 4),
            "suspicious_routes_hit": suspicious_hits,
            "canary_triggers": canary_count,
            "repeated_hits": repeats,
        }
        rate = (not_found_requests / total_requests) if total_requests > 0 else 0.0
        
        # Canary triggers
        canary = forensics.count_documents({"action": "canary_triggered"})
        
        # Suspicious routes are request events observed while the session was in DECOY.
        suspicious_hits = forensics.count_documents({
            "mode": "DECOY",
            "action": {"$in": request_actions},
        })
        
        # Repeated hits (burst activity: grouping by route and IP/session to find high volume)
        repeats = list(forensics.aggregate([
            {"$match": {"action": {"$in": request_actions}}},
            {"$group": {
                "_id": {"route": "$route", "session_id": "$session_id"},
                "count": {"$sum": 1}
            }},
            {"$match": {"count": {"$gt": 10}}},
            {"$sort": {"count": -1}},
            {"$limit": 5}
        ]))
        
        return {
            "not_found_rate": round(rate, 4),
            "suspicious_routes_hit": suspicious_hits,
            "canary_triggers": canary,
            "repeated_hits": [{"route": r["_id"]["route"], "session_id": r["_id"]["session_id"], "count": r["count"]} for r in repeats]
        }

    # ------------------------------------------------------------------
    # In-memory fallbacks when MongoDB is not running (e.g. dev / testing)
    # ------------------------------------------------------------------

    def _read_log_events(self) -> list[dict[str, Any]]:
        log_file = Path("app/forensics/logs/storefront_events.jsonl")
        if not log_file.exists():
            return []
        events = []
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        events.append(json.loads(line))
        except Exception:
            pass
        return events

    def _get_fallback_dashboard_overview(self) -> dict[str, int]:
        from app.session.store import session_store
        from app.stores import (
            real_cart_store,
            decoy_cart_store,
            real_wishlist_store,
            decoy_wishlist_store,
            real_order_store,
            decoy_order_store,
        )

        coll = session_store._get_collection()
        sessions = getattr(coll, "_storage", {})

        now = datetime.utcnow()
        active_threshold = now - timedelta(minutes=15)

        total_sessions = len(sessions)
        active_sessions = sum(1 for s in sessions.values() if s.get("last_activity", now) > active_threshold)
        suspicious_sessions = sum(1 for s in sessions.values() if s.get("risk_score", 0.0) >= 0.60)
        decoy_sessions = sum(1 for s in sessions.values() if s.get("routing_state") == "DECOY")

        cart_count = 0
        for store in (real_cart_store, decoy_cart_store):
            if hasattr(store, "_fallback"):
                cart_count += sum(len(v) for v in store._fallback._data.values())

        wishlist_count = 0
        for store in (real_wishlist_store, decoy_wishlist_store):
            if hasattr(store, "_fallback"):
                wishlist_count += sum(len(v) for v in store._fallback._data.values())

        orders_count = 0
        for store in (real_order_store, decoy_order_store):
            if hasattr(store, "_fallback"):
                orders_count += sum(len(v) for v in store._fallback._data.values())

        return {
            "total_sessions": max(total_sessions, 1),
            "active_sessions": max(active_sessions, 1),
            "total_orders": orders_count,
            "total_cart_items": max(cart_count, 1),
            "total_wishlist_items": max(wishlist_count, 1),
            "suspicious_sessions": suspicious_sessions,
            "decoy_sessions": decoy_sessions,
        }

    def _get_fallback_session_trends(self) -> list[dict[str, Any]]:
        now = datetime.utcnow()
        return [
            {"time": (now - timedelta(minutes=15)).strftime("%H:%M"), "active_sessions": 1},
            {"time": now.strftime("%H:%M"), "active_sessions": 2},
        ]

    def _get_fallback_forensic_summary(self) -> dict[str, Any]:
        events = self._read_log_events()
        action_counts = Counter(e.get("action") for e in events if e.get("action"))
        route_counts = Counter(e.get("route") for e in events if e.get("route"))

        return {
            "common_actions": [{"action": k, "count": v} for k, v in action_counts.most_common(5)],
            "targeted_routes": [{"route": k, "count": v} for k, v in route_counts.most_common(5)],
            "suspicious_sessions": [],
        }

    def _get_fallback_sessions(
        self, limit: int = 50, skip: int = 0, routing_state: Optional[str] = None, min_risk: Optional[float] = None
    ) -> list[SessionRecord]:
        from app.session.store import session_store
        coll = session_store._get_collection()
        sessions = getattr(coll, "_storage", {})

        now = datetime.utcnow()
        results = []
        for sid, s in list(sessions.items()):
            state = s.get("routing_state", "REAL")
            risk = float(s.get("risk_score", 0.0))
            if routing_state and state != routing_state:
                continue
            if min_risk is not None and risk < min_risk:
                continue

            last_act = s.get("last_activity", now)
            status = "active" if (now - last_act) < timedelta(minutes=15) else "terminated"
            results.append(
                SessionRecord(
                    session_id=sid,
                    user_id=s.get("user_id"),
                    routing_state=state,
                    risk_score=round(risk, 4),
                    created_at=s.get("created_at", now),
                    last_activity=last_act,
                    status=status,
                )
            )
        return results[skip : skip + limit]

    def _get_fallback_session_details(self, session_id: str) -> Optional[dict[str, Any]]:
        from app.session.store import session_store
        from app.stores import (
            real_cart_store,
            decoy_cart_store,
            real_wishlist_store,
            decoy_wishlist_store,
            real_order_store,
            decoy_order_store,
        )

        coll = session_store._get_collection()
        sessions = getattr(coll, "_storage", {})
        session = sessions.get(session_id)
        if not session:
            events = self._read_log_events()
            matching = [e for e in events if e.get("session_id") == session_id]
            if not matching:
                return None
            last_evt = matching[-1]
            session = {
                "session_id": session_id,
                "user_id": last_evt.get("user_id"),
                "routing_state": last_evt.get("mode", "REAL"),
                "risk_score": last_evt.get("risk_score", 0.0),
            }

        events = self._read_log_events()
        timeline = [
            {
                "timestamp": e.get("timestamp"),
                "action": e.get("action"),
                "route": e.get("route"),
                "payload": e.get("payload"),
                "mode": e.get("mode"),
            }
            for e in events
            if e.get("session_id") == session_id
        ]

        cart = []
        for store in (real_cart_store, decoy_cart_store):
            for item in store.get_items(session_id):
                cart.append({"product_id": item.product_id, "quantity": item.quantity})

        wishlist = []
        for store in (real_wishlist_store, decoy_wishlist_store):
            for item in store.get_items(session_id):
                wishlist.append({"product_id": item.product_id})

        orders = []
        for store in (real_order_store, decoy_order_store):
            for order in store.get_orders(session_id):
                orders.append({
                    "order_id": order.order_id,
                    "total_value": order.total_amount,
                    "items": [i.model_dump() for i in order.items],
                    "created_at": order.placed_at,
                })

        return {
            "session_id": session["session_id"],
            "user_id": session.get("user_id"),
            "mode": session.get("routing_state", "REAL"),
            "risk_score": session.get("risk_score", 0.0),
            "timeline": timeline,
            "cart_activity": cart,
            "wishlist_activity": wishlist,
            "orders": orders,
        }

    def _get_fallback_attacks(self) -> dict[str, Any]:
        events = self._read_log_events()
        total_reqs = 0
        not_founds = 0
        canary_count = 0
        suspicious_hits = 0
        repeats_counter = Counter()

        for e in events:
            action = e.get("action", "")
            if action == "canary_triggered":
                canary_count += 1
            if e.get("mode") == "DECOY" and action == "request_processed":
                suspicious_hits += 1
            if action == "request_processed":
                total_reqs += 1
                status_code = e.get("payload", {}).get("status_code")
                if status_code == 404:
                    not_founds += 1
                route = e.get("route", "")
                sid = e.get("session_id", "")
                if route and sid:
                    repeats_counter[(route, sid)] += 1

        repeats = [
            {"route": k[0], "session_id": k[1], "count": v}
            for k, v in repeats_counter.most_common(5)
            if v > 10
        ]

        rate = (not_founds / total_reqs) if total_reqs > 0 else 0.0
        return {
            "not_found_rate": round(rate, 4),
            "suspicious_routes_hit": suspicious_hits,
            "canary_triggers": canary_count,
            "repeated_hits": repeats,
        }

# Singleton instance
admin_repo = MongoAdminRepository()


def get_admin_repo() -> MongoAdminRepository:
    return admin_repo
