"""
Central forensic sink.

Primary sink: JSONL file (v1 default).
Secondary sink: MongoDB collection when configured.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Any, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)

DEFAULT_LOG_FILE = Path("app/forensics/logs/storefront_events.jsonl")
ASCENDING = 1
GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

if TYPE_CHECKING:
    from pymongo.collection import Collection
else:
    Collection = Any


def _load_pymongo() -> tuple[type[Any], type[Exception]]:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError

    return MongoClient, PyMongoError


class ForensicEventSink:
    def __init__(self, log_file: Optional[Path] = None) -> None:
        self._log_file = log_file or DEFAULT_LOG_FILE
        self._lock = Lock()
        self._mongo_client: Optional[Any] = None
        self._mongo_collection: Optional[Collection] = None
        self._mongo_index_ready = False
        self._mongo_connection_failed = False
        self._last_hash = GENESIS_HASH

    def get_log_file(self) -> Path:
        return self._log_file

    def set_log_file(self, log_file: Path) -> None:
        with self._lock:
            self._log_file = log_file

    def _ensure_log_dir(self) -> None:
        self._log_file.parent.mkdir(parents=True, exist_ok=True)

    def _sign_and_chain_record(self, record: dict[str, Any]) -> dict[str, Any]:
        """Calculates a chained HMAC-SHA256 signature for tamper-evident logging."""
        settings = get_settings()
        secret = settings.jwt_secret.encode("utf-8")
        prev_hash = self._last_hash

        # Canonical string representation of payload
        canonical_content = json.dumps(record, sort_keys=True, ensure_ascii=True)
        combined = f"{prev_hash}:{canonical_content}".encode("utf-8")
        curr_hash = hashlib.sha256(combined).hexdigest()
        sig = hmac.new(secret, curr_hash.encode("utf-8"), hashlib.sha256).hexdigest()

        self._last_hash = curr_hash

        signed_record = record.copy()
        signed_record["_crypto_chain"] = {
            "prev_hash": prev_hash,
            "hash": curr_hash,
            "signature": sig,
        }
        return signed_record

    def _write_jsonl(self, record: dict[str, Any]) -> None:
        try:
            self._ensure_log_dir()
            with self._lock:
                chained_record = self._sign_and_chain_record(record)
                with open(self._log_file, "a", encoding="utf-8") as handle:
                    handle.write(json.dumps(chained_record, ensure_ascii=True) + "\n")
        except Exception as exc:
            # Shield application from logging I/O failures (disk full, read-only permissions)
            logger.error("Forensic JSONL log writing failed: %s", exc)

    def _get_mongo_collection(self) -> Optional[Collection]:
        if self._mongo_connection_failed:
            return None
        if self._mongo_collection is not None:
            return self._mongo_collection

        settings = get_settings()
        if not settings.mongodb_uri:
            return None

        MongoClient, PyMongoError = _load_pymongo()
        try:
            self._mongo_client = MongoClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
                connectTimeoutMS=settings.mongodb_timeout_ms,
                socketTimeoutMS=settings.mongodb_timeout_ms,
            )
            db = self._mongo_client[settings.mongodb_db_name]
            self._mongo_collection = db[settings.mongodb_forensic_collection]

            if not self._mongo_index_ready:
                self._mongo_collection.create_index(
                    [("session_id", ASCENDING), ("timestamp", ASCENDING)],
                    name="forensic_session_ts_idx",
                )
                self._mongo_collection.create_index(
                    [("mode", ASCENDING), ("action", ASCENDING)],
                    name="forensic_mode_action_idx",
                )
                self._mongo_index_ready = True
        except (PyMongoError, Exception) as e:
            logger.warning("Forensics MongoDB connection failed: %s", e)
            self._mongo_connection_failed = True
            self._mongo_collection = None
            self._mongo_client = None
            return None

        return self._mongo_collection

    def _write_mongo(self, record: dict[str, Any]) -> None:
        try:
            collection = self._get_mongo_collection()
            if collection is None:
                return
            collection.insert_one(record)
        except Exception as exc:
            logger.warning("Forensics MongoDB write skipped: %s", exc)

    def write(self, record: dict[str, Any]) -> None:
        self._write_jsonl(record)
        self._write_mongo(record)


forensic_sink = ForensicEventSink()


def write_forensic_event(record: dict[str, Any]) -> None:
    forensic_sink.write(record)


def verify_log_chain(log_file: Path) -> dict[str, Any]:
    """
    Validates cryptographic HMAC-SHA256 hash chaining across a forensic audit log.
    Returns status, verified event count, and tamper details.
    """
    settings = get_settings()
    secret = settings.jwt_secret.encode("utf-8")
    if not log_file.exists():
        return {"status": "missing_file", "events_verified": 0}

    last_hash = GENESIS_HASH
    verified = 0

    with open(log_file, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                chain = record.get("_crypto_chain")
                if not chain:
                    # Legacy or unsigned entry
                    continue

                if chain.get("prev_hash") != last_hash:
                    return {
                        "status": "tampered",
                        "error": f"Broken chain at line {idx}: prev_hash mismatch",
                        "line": idx,
                        "events_verified": verified,
                    }

                clean_record = {k: v for k, v in record.items() if k != "_crypto_chain"}
                canonical = json.dumps(clean_record, sort_keys=True, ensure_ascii=True)
                expected_hash = hashlib.sha256(f"{last_hash}:{canonical}".encode("utf-8")).hexdigest()
                expected_sig = hmac.new(secret, expected_hash.encode("utf-8"), hashlib.sha256).hexdigest()

                if chain.get("hash") != expected_hash or chain.get("signature") != expected_sig:
                    return {
                        "status": "tampered",
                        "error": f"Invalid signature or hash at line {idx}",
                        "line": idx,
                        "events_verified": verified,
                    }

                last_hash = expected_hash
                verified += 1
            except Exception as e:
                return {"status": "corrupt_entry", "line": idx, "error": str(e), "events_verified": verified}

    return {"status": "valid", "events_verified": verified}
