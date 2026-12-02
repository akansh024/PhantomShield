from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from typing import TYPE_CHECKING, Any

from app.core.config import get_settings

ASCENDING = 1

if TYPE_CHECKING:
    from pymongo.collection import Collection
else:
    Collection = Any


def _load_pymongo() -> tuple[type[Any], type[Exception], type[Exception]]:
    from pymongo import MongoClient
    from pymongo.errors import DuplicateKeyError, PyMongoError

    return MongoClient, DuplicateKeyError, PyMongoError


class MongoRepositoryError(Exception):
    """Base error for Mongo-backed repository operations."""


class MongoConfigurationError(MongoRepositoryError):
    """Raised when MongoDB settings are missing or invalid."""


class MongoUnavailableError(MongoRepositoryError):
    """Raised when MongoDB is unreachable."""


class DuplicateUserError(MongoRepositoryError):
    """Raised when trying to create a user that already exists."""


class InMemoryUserCollection:
    def __init__(self) -> None:
        self._storage: dict[str, dict[str, Any]] = {}

    def find_one(self, filter: dict[str, Any]) -> Optional[dict[str, Any]]:
        email = filter.get("email")
        if email and email in self._storage:
            return self._storage[email].copy()
        for doc in self._storage.values():
            if all(doc.get(k) == v for k, v in filter.items()):
                return doc.copy()
        return None

    def insert_one(self, document: dict[str, Any]):
        class InsertResult:
            def __init__(self, inserted_id):
                self.inserted_id = inserted_id

        email = document["email"]
        if email in self._storage:
            raise DuplicateUserError("User already exists.")
        import uuid
        doc_id = str(uuid.uuid4())
        doc = document.copy()
        doc["_id"] = doc_id
        self._storage[email] = doc
        return InsertResult(doc_id)

    def create_index(self, *args, **kwargs):
        pass


class MongoUserRepository:
    def __init__(self) -> None:
        self._client: Any | None = None
        self._collection: Any | None = None
        self._lock = Lock()
        self._index_ensured = False

    def _get_collection(self) -> Any:
        if self._collection is not None:
            return self._collection

        with self._lock:
            if self._collection is not None:
                return self._collection

            settings = get_settings()
            if not settings.mongodb_uri:
                if settings.environment in ("development", "testing"):
                    self._collection = InMemoryUserCollection()
                    return self._collection
                raise MongoConfigurationError(
                    "MONGODB_URI is not configured. Set it in your environment."
                )

            MongoClient, _, PyMongoError = _load_pymongo()
            try:
                self._client = MongoClient(
                    settings.mongodb_uri,
                    serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
                    connectTimeoutMS=settings.mongodb_timeout_ms,
                    socketTimeoutMS=settings.mongodb_timeout_ms,
                )
                db = self._client[settings.mongodb_db_name]
                self._collection = db[settings.mongodb_users_collection]

                if not self._index_ensured:
                    self._collection.create_index(
                        [("email", ASCENDING)],
                        unique=True,
                        name="users_email_unique",
                    )
                    self._index_ensured = True
            except PyMongoError as exc:
                self._collection = None
                self._client = None
                raise MongoUnavailableError("Unable to connect to MongoDB.") from exc

        return self._collection

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        try:
            user = self._get_collection().find_one({"email": email})
        except _load_pymongo()[2] as exc:
            raise MongoUnavailableError("Unable to read user from MongoDB.") from exc

        if not user:
            return None

        user["_id"] = str(user["_id"])
        return user

    def create_user(self, name: str, email: str, hashed_password: str) -> dict[str, Any]:
        document: dict[str, Any] = {
            "name": name,
            "email": email,
            "hashed_password": hashed_password,
            "created_at": datetime.now(timezone.utc),
        }

        try:
            result = self._get_collection().insert_one(document)
        except _load_pymongo()[1] as exc:
            raise DuplicateUserError("User already exists.") from exc
        except _load_pymongo()[2] as exc:
            raise MongoUnavailableError("Unable to create user in MongoDB.") from exc

        document["_id"] = str(result.inserted_id)
        return document

    def close(self) -> None:
        with self._lock:
            if self._client is not None:
                self._client.close()
            self._client = None
            self._collection = None
            self._index_ensured = False


_repo = MongoUserRepository()


def get_user_by_email(email: str) -> dict[str, Any] | None:
    return _repo.get_user_by_email(email)


def create_user(name: str, email: str, hashed_password: str) -> dict[str, Any]:
    return _repo.create_user(name=name, email=email, hashed_password=hashed_password)


def close_mongo_connection() -> None:
    _repo.close()
