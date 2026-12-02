"""
PhantomShield - PostgreSQL Relational Database Models.

Defines schemas for real users, production catalogs, authenticated orders,
and Security Operations Center (SOC) operators.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text, JSON
from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UserDB(Base):
    """
    Legitimate registered user accounts in the REAL environment.
    """
    __tablename__ = "users"

    id = Column(String(64), primary_key=True, default=lambda: f"usr_{uuid.uuid4().hex[:12]}")
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    hashed_password = Column(String(512), nullable=False)  # Argon2id hash
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)


class OperatorDB(Base):
    """
    Security Operations Center (SOC) analyst credentials.
    """
    __tablename__ = "operators"

    id = Column(String(64), primary_key=True, default=lambda: f"op_{uuid.uuid4().hex[:8]}")
    operator_id = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    role = Column(String(100), default="Security Analyst", nullable=False)
    hashed_passcode = Column(String(512), nullable=False)  # Argon2id hash
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)


class ProductDB(Base):
    """
    Real storefront production product catalog.
    """
    __tablename__ = "products"

    id = Column(String(64), primary_key=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), index=True, nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    original_price = Column(Float, nullable=False)
    category_id = Column(String(64), index=True, nullable=False)
    category_name = Column(String(128), nullable=False)
    stock = Column(Integer, default=10, nullable=False)
    rating = Column(Float, default=4.5, nullable=False)
    review_count = Column(Integer, default=10, nullable=False)
    thumbnail = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)


class OrderDB(Base):
    """
    Real storefront completed purchase transactions.
    """
    __tablename__ = "orders"

    id = Column(String(64), primary_key=True)  # ORD-YYYYMMDD-XXXX
    session_id = Column(String(128), index=True, nullable=False)
    user_id = Column(String(64), index=True, nullable=True)
    total_amount = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)
    discount = Column(Float, default=0.0, nullable=False)
    delivery_fee = Column(Float, default=0.0, nullable=False)
    status = Column(String(64), default="CONFIRMED", nullable=False)
    shipping_address = Column(JSON, nullable=False)
    items = Column(JSON, nullable=False)
    promo_code = Column(String(64), nullable=True)
    placed_at = Column(DateTime, default=_utc_now, nullable=False)
