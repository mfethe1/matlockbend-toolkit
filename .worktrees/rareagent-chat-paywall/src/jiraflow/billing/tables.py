"""
SQLAlchemy ORM models for billing tables (promotions, redemptions).
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from jiraflow.core.database import Base


class PromotionModel(Base):
    """Promotion codes for discounts."""

    __tablename__ = "promotions"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    discount_type: Mapped[str] = mapped_column(String(50), nullable=False)  # percent, fixed, trial_extension
    discount_value: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_months: Mapped[int] = mapped_column(Integer, default=1)

    max_redemptions: Mapped[int] = mapped_column(Integer, nullable=True)
    redemption_count: Mapped[int] = mapped_column(Integer, default=0)
    min_plan_type: Mapped[str] = mapped_column(String(50), default="starter")

    valid_from: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    valid_until: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active")  # active, expired, exhausted, disabled

    stripe_coupon_id: Mapped[str] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    redemptions: Mapped[list["PromotionRedemptionModel"]] = relationship(
        back_populates="promotion", cascade="all, delete-orphan"
    )


class PromotionRedemptionModel(Base):
    """Record of a promotion code redemption."""

    __tablename__ = "promotion_redemptions"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    promotion_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("promotions.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Snapshot of redemption details
    promotion_code: Mapped[str] = mapped_column(String(50), nullable=False)
    plan_type: Mapped[str] = mapped_column(String(50), nullable=False)
    discount_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    original_price: Mapped[int] = mapped_column(Integer, nullable=False)
    final_price: Mapped[int] = mapped_column(Integer, nullable=False)
    
    redeemed_by_user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    
    redeemed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    stripe_coupon_applied: Mapped[bool] = mapped_column(Boolean, default=False)
    
    metadata_json: Mapped[str] = mapped_column(Text, nullable=True)  # JSON string

    # Relationships
    promotion: Mapped["PromotionModel"] = relationship(back_populates="redemptions")
    organization: Mapped["OrganizationModel"] = relationship()
