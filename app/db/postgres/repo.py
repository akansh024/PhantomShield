"""
PhantomShield - PostgreSQL Repository Implementations.

Handles relational persistence for registered users, product catalog, orders,
and SOC operators with Argon2id password security.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.db.base import Base, SessionLocal, engine
from app.db.postgres.models import OperatorDB, OrderDB, ProductDB, UserDB

logger = logging.getLogger(__name__)


def init_db() -> None:
    """
    Initializes database tables and seeds the initial SOC operator.
    """
    try:
        Base.metadata.create_all(bind=engine)
        _seed_default_operator()
    except Exception as exc:
        logger.warning("Database schema initialization warning: %s", exc)


def _seed_default_operator() -> None:
    """
    Seeds default SOC operator account using Argon2id hashing if not present.
    """
    settings = get_settings()
    db: Session = SessionLocal()
    try:
        existing = db.query(OperatorDB).filter(OperatorDB.operator_id == settings.admin_operator_id).first()
        if not existing:
            hashed_pass = hash_password(settings.admin_passcode)
            operator = OperatorDB(
                operator_id=settings.admin_operator_id,
                name=settings.admin_operator_name,
                role=settings.admin_operator_role,
                hashed_passcode=hashed_pass,
            )
            db.add(operator)
            db.commit()
            logger.info("Seeded SOC operator '%s' with Argon2id protection", settings.admin_operator_id)
    except Exception as exc:
        db.rollback()
        logger.warning("Operator seeding failed: %s", exc)
    finally:
        db.close()


class PostgresUserRepository:
    def __init__(self, db: Optional[Session] = None) -> None:
        self._db = db

    def _get_db(self) -> Session:
        return self._db if self._db is not None else SessionLocal()

    def get_by_email(self, email: str) -> Optional[UserDB]:
        db = self._get_db()
        try:
            return db.query(UserDB).filter(UserDB.email == email.lower().strip()).first()
        finally:
            if self._db is None:
                db.close()

    def get_by_id(self, user_id: str) -> Optional[UserDB]:
        db = self._get_db()
        try:
            return db.query(UserDB).filter(UserDB.id == user_id).first()
        finally:
            if self._db is None:
                db.close()

    def create_user(self, name: str, email: str, password_plain: str) -> UserDB:
        db = self._get_db()
        try:
            hashed = hash_password(password_plain)
            user = UserDB(name=name, email=email.lower().strip(), hashed_password=hashed)
            db.add(user)
            db.commit()
            db.refresh(user)
            return user
        except Exception:
            db.rollback()
            raise
        finally:
            if self._db is None:
                db.close()

    def verify_credentials(self, email: str, password_plain: str) -> Optional[UserDB]:
        user = self.get_by_email(email)
        if not user or not user.is_active:
            return None
        if verify_password(password_plain, user.hashed_password):
            return user
        return None


class PostgresOperatorRepository:
    def __init__(self, db: Optional[Session] = None) -> None:
        self._db = db

    def _get_db(self) -> Session:
        return self._db if self._db is not None else SessionLocal()

    def verify_operator(self, operator_id: str, passcode_plain: str) -> Optional[OperatorDB]:
        settings = get_settings()
        # First check DB
        db = self._get_db()
        try:
            operator = db.query(OperatorDB).filter(OperatorDB.operator_id == operator_id).first()
            if operator and operator.is_active:
                if verify_password(passcode_plain, operator.hashed_passcode):
                    return operator
        except Exception as exc:
            logger.warning("Database operator lookup query failed: %s", exc)
        finally:
            if self._db is None:
                db.close()

        # Fallback to configured admin credentials
        if operator_id == settings.admin_operator_id and passcode_plain == settings.admin_passcode:
            return OperatorDB(
                operator_id=settings.admin_operator_id,
                name=settings.admin_operator_name,
                role=settings.admin_operator_role,
                hashed_passcode="",
            )
        return None


# Initialize schema on module import
init_db()
