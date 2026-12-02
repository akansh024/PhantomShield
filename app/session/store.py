"""
PhantomShield - Server-side persistent session store using MongoDB.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import TYPE_CHECKING, Any, Optional

from app.core.config import get_settings
from app.session.constants import SESSION_EXPIRY_SECONDS
from app.session.models import SessionState

SESSION_ID_BYTES = 32
ASCENDING = 1

try:
    from pymongo.errors import PyMongoError
except ImportError:
    PyMongoError = Exception  # type: ignore

if TYPE_CHECKING:
    from pymongo.collection import Collection
else:
    Collection = Any


class InMemorySessionCollection:
    def __init__(self) -> None:
        self._storage: dict[str, dict[str, Any]] = {}

    def create_index(self, *args: Any, **kwargs: Any) -> None:
        return None

    def insert_one(self, doc: dict[str, Any]) -> None:
        self._storage[doc["session_id"]] = doc.copy()

    def find_one(self, filter: dict[str, Any]) -> Optional[dict[str, Any]]:
        if not filter:
            return next(iter(self._storage.values()), None)
        for doc in self._storage.values():
            if all(doc.get(key) == value for key, value in filter.items()):
                return doc.copy()
        return None

    def replace_one(self, filter: dict[str, Any], new_doc: dict[str, Any], upsert: bool = False) -> None:
        existing = self.find_one(filter)
        if existing:
            self._storage[existing["session_id"]] = new_doc.copy()
        elif upsert:
            self._storage[new_doc["session_id"]] = new_doc.copy()

    def update_one(self, filter: dict[str, Any], update: dict[str, Any]) -> None:
        existing = self.find_one(filter)
        if not existing:
            return
        if "$set" in update:
            session_id = existing["session_id"]
            updated = existing.copy()
            updated.update(update["$set"])
            self._storage[session_id] = updated

    def delete_one(self, filter: dict[str, Any]) -> None:
        existing = self.find_one(filter)
        if existing:
            self._storage.pop(existing["session_id"], None)

    def delete_many(self, filter: dict[str, Any]) -> None:
        if not filter:
            self._storage.clear()
            return
        to_delete = [sid for sid, doc in self._storage.items() if all(doc.get(key) == value for key, value in filter.items())]
        for session_id in to_delete:
            self._storage.pop(session_id, None)

    def count_documents(self, filter: dict[str, Any]) -> int:
        if not filter:
            return len(self._storage)
        return sum(1 for doc in self._storage.values() if all(doc.get(key) == value for key, value in filter.items()))


def _load_pymongo() -> tuple[type[Any], type[Exception]]:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError

    return MongoClient, PyMongoError


class MongoSessionStore:
    def __init__(self) -> None:
        self._client: Optional[Any] = None
        self._collection: Optional[Collection] = None
        self._lock = Lock()
        self._index_ensured = False
        self._connection_failed = False

    def _get_collection(self) -> Optional[Collection]:
        if self._collection is not None:
            return self._collection
        if self._connection_failed:
            self._collection = InMemorySessionCollection()
            return self._collection

        with self._lock:
            if self._collection is not None:
                return self._collection
            if self._connection_failed:
                self._collection = InMemorySessionCollection()
                return self._collection

            settings = get_settings()
            if not settings.mongodb_uri:
                self._collection = InMemorySessionCollection()
                return self._collection

            MongoClient, PyMongoError = _load_pymongo()
            try:
                self._client = MongoClient(
                    settings.mongodb_uri,
                    serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
                    connectTimeoutMS=settings.mongodb_timeout_ms,
                    socketTimeoutMS=settings.mongodb_timeout_ms,
                )
                db = self._client[settings.mongodb_db_name]
                self._collection = db[settings.mongodb_sessions_collection]

                if not self._index_ensured:
                    # Index for fast lookup and TTL for automatic cleanup
                    self._collection.create_index([("session_id", ASCENDING)], unique=True)
                    # MongoDB TTL index to automatically expire sessions
                    self._collection.create_index(
                        [("last_activity", ASCENDING)],
                        expireAfterSeconds=SESSION_EXPIRY_SECONDS,
                    )
                    self._index_ensured = True
            except (PyMongoError, Exception) as e:
                print(f"⚠️  Session MongoDB connection failed: {e}")
                print("⚠️  Falling back to in-memory sessions for development")
                self._connection_failed = True
                self._collection = InMemorySessionCollection()
                self._client = None
            return self._collection

    def _new_session_id(self) -> str:
        return secrets.token_urlsafe(SESSION_ID_BYTES)

    def _is_valid_session_id(self, session_id: str) -> bool:
        return bool(session_id and len(session_id) >= 20)

    def _serialize(self, state: SessionState) -> dict[str, Any]:
        return {
            "session_id": state.session_id,
            "user_id": state.user_id,
            "routing_state": state.routing_state,
            "risk_score": state.risk_score,
            "created_at": state.created_at,
            "last_activity": state.last_activity,
            "user_name": state.user_name,
            "flags": state.flags,
        }

    def _deserialize(self, doc: dict[str, Any]) -> SessionState:
        return SessionState(
            session_id=doc["session_id"],
            user_id=doc.get("user_id"),
            routing_state=doc.get("routing_state", "REAL"),
            risk_score=doc.get("risk_score", 0.0),
            created_at=doc.get("created_at", datetime.now(timezone.utc).replace(tzinfo=None)),
            last_activity=doc.get("last_activity", datetime.now(timezone.utc).replace(tzinfo=None)),
            user_name=doc.get("user_name"),
            flags=doc.get("flags", {}),
        )

    def get_session(self, session_id: str) -> Optional[SessionState]:
        if not self._is_valid_session_id(session_id):
            return None

        collection = self._get_collection()
        if collection is None:
            return None

        try:
            doc = collection.find_one({"session_id": session_id})
            if not doc:
                return None

            state = self._deserialize(doc)
            
            # Manually check expiry since TTL background thread might not have run yet
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            if (now - state.last_activity).total_seconds() > SESSION_EXPIRY_SECONDS:
                collection.delete_one({"session_id": session_id})
                return None
                
            state.update_activity()
            # Update last_activity in DB
            collection.update_one(
                {"session_id": session_id}, {"$set": {"last_activity": state.last_activity}}
            )
            return state
        except PyMongoError:
            return None

    def create_session(self) -> SessionState:
        session = SessionState(session_id=self._new_session_id())
        collection = self._get_collection()
        if collection is not None:
            try:
                collection.insert_one(self._serialize(session))
            except PyMongoError:
                pass
        return session

    def save_session(self, state: SessionState) -> None:
        """
        Manually save session state changes (routing, risk, etc).
        """
        collection = self._get_collection()
        if collection is None:
            return

        try:
            collection.replace_one(
                {"session_id": state.session_id}, self._serialize(state), upsert=True
            )
        except PyMongoError:
            pass

    def rotate_session(self, old_id: str) -> SessionState:
        collection = self._get_collection()
        
        # 1. Fetch old state
        old_doc = None
        if collection is not None:
            try:
                old_doc = collection.find_one({"session_id": old_id})
            except PyMongoError:
                pass

        # 2. Create new state based on old state or fresh
        if not old_doc:
            new_state = SessionState(session_id=self._new_session_id())
        else:
            old_state = self._deserialize(old_doc)
            new_state = SessionState(
                session_id=self._new_session_id(),
                user_id=old_state.user_id,
                routing_state=old_state.routing_state,
                risk_score=old_state.risk_score,
                created_at=old_state.created_at,
                last_activity=datetime.now(timezone.utc).replace(tzinfo=None),
                user_name=old_state.user_name,
                flags=old_state.flags.copy(),
            )

        # 3. Save new and cleanup old
        if collection is not None:
            try:
                collection.insert_one(self._serialize(new_state))
                collection.delete_one({"session_id": old_id})
            except PyMongoError:
                pass

        return new_state

    def delete_session(self, session_id: str) -> None:
        if not self._is_valid_session_id(session_id):
            return

        collection = self._get_collection()
        if collection is None:
            return

        try:
            collection.delete_one({"session_id": session_id})
        except PyMongoError:
            pass

    def cleanup_expired(self) -> int:
        """
        MongoDB TTL index handles this automatically, 
        but we keep the method for interface compatibility.
        """
        return 0


# Singleton instance
session_store = MongoSessionStore()


def get_session_store() -> MongoSessionStore:
    return session_store
