"""
PhantomShield - PostgreSQL Engine and Session Configuration.

Connects to PostgreSQL in production/docker and provides a fallback SQLite
engine during offline local development and testing.
"""

from __future__ import annotations

import logging
import os
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import StaticPool

logger = logging.getLogger(__name__)

Base = declarative_base()

POSTGRES_USER = os.getenv("POSTGRES_USER", "phantom_admin")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "phantom_secure_pass_2026")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "phantomshield_real")

POSTGRES_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"


def create_db_engine():
    try:
        # Short timeout to avoid hanging if Postgres container is not running locally
        engine = create_engine(
            POSTGRES_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 1},
        )
        with engine.connect():
            pass
        logger.info("Successfully connected to PostgreSQL at %s:%s", POSTGRES_HOST, POSTGRES_PORT)
        return engine
    except Exception as exc:
        env = os.getenv("PHANTOM_ENV", os.getenv("ENVIRONMENT", "development")).lower().strip()
        if env == "production":
            logger.critical("FATAL: PostgreSQL connection failed in production environment (%s). Halting to prevent data loss.", exc)
            raise RuntimeError(f"FATAL: Database connection failure in production environment: {exc}") from exc
        logger.warning("PostgreSQL connection unavailable (%s). Falling back to SQLite local dev store.", exc)
        return create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
