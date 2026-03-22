"""Referral codes system for user acquisition and growth."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import structlog
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.billing.models import Referral, ReferralCode

logger = structlog.get_logger()


class ReferralResult(BaseModel):
    success: bool
    referral: Referral | None = None
    error: str | None = None


class ReferralCodeResult(BaseModel):
    success: bool
    code: ReferralCode | None = None
    error: str | None = None


class ReferralService:
    DEFAULT_REWARD_AMOUNT = 1000

    def __init__(self, db: AsyncSession | None = None):
        self.db = db
        self._codes: dict[str, ReferralCode] = {}
        self._referrals: dict[UUID, list[Referral]] = {}

    async def create_referral_code(
        self,
        organization_id: UUID,
        user_id: UUID | None = None,
        custom_code: str | None = None,
        reward_amount: int | None = None,
        max_referrals: int | None = None,
        expires_at: datetime | None = None,
    ) -> ReferralCodeResult:
        if custom_code:
            code_str = custom_code.upper().strip()
            if code_str in self._codes:
                return ReferralCodeResult(success=False, error="Code already exists")
        else:
            code_str = f"REF-{uuid4().hex[:8].upper()}"

        code = ReferralCode(
            code=code_str,
            owner_organization_id=organization_id,
            owner_user_id=user_id,
            reward_amount=reward_amount or self.DEFAULT_REWARD_AMOUNT,
            max_referrals=max_referrals,
            expires_at=expires_at,
        )

        self._codes[code_str] = code

        logger.info(
            "referral_code_created",
            code=code_str,
            organization_id=str(organization_id),
        )

        return ReferralCodeResult(success=True, code=code)

    async def validate_referral_code(self, code: str) -> ReferralCodeResult:
        code = code.upper().strip()
        referral_code = self._codes.get(code)

        if not referral_code:
            return ReferralCodeResult(success=False, error="Invalid referral code")

        if not referral_code.is_active:
            return ReferralCodeResult(success=False, error="Referral code is no longer active")

        if referral_code.expires_at and datetime.now(UTC) > referral_code.expires_at:
            return ReferralCodeResult(success=False, error="Referral code has expired")

        if (
            referral_code.max_referrals
            and referral_code.referral_count >= referral_code.max_referrals
        ):
            return ReferralCodeResult(success=False, error="Referral code has reached maximum uses")

        return ReferralCodeResult(success=True, code=referral_code)

    async def record_referral(
        self,
        code: str,
        referred_organization_id: UUID,
        referred_email: str,
    ) -> ReferralResult:
        validation = await self.validate_referral_code(code)
        if not validation.success or not validation.code:
            return ReferralResult(success=False, error=validation.error)

        referral_code = validation.code

        referral = Referral(
            referral_code_id=referral_code.id,
            referrer_organization_id=referral_code.owner_organization_id,
            referred_organization_id=referred_organization_id,
            referred_user_email=referred_email,
            reward_amount=referral_code.reward_amount,
            status="pending",
        )

        if referral_code.id not in self._referrals:
            self._referrals[referral_code.id] = []
        self._referrals[referral_code.id].append(referral)

        referral_code.referral_count += 1
        self._codes[code.upper()] = referral_code

        logger.info(
            "referral_recorded",
            code=code,
            referrer_org_id=str(referral_code.owner_organization_id),
            referred_org_id=str(referred_organization_id),
        )

        return ReferralResult(success=True, referral=referral)

    async def convert_referral(
        self,
        referral_id: UUID,
        subscription_amount: int,
    ) -> ReferralResult:
        for code_id, referrals in self._referrals.items():
            for referral in referrals:
                if referral.id == referral_id:
                    referral.status = "converted"
                    referral.converted_at = datetime.now(UTC)

                    for code in self._codes.values():
                        if code.id == code_id:
                            code.total_revenue_generated += subscription_amount
                            break

                    logger.info(
                        "referral_converted",
                        referral_id=str(referral_id),
                        subscription_amount=subscription_amount,
                    )

                    return ReferralResult(success=True, referral=referral)

        return ReferralResult(success=False, error="Referral not found")

    async def pay_referral_reward(self, referral_id: UUID) -> ReferralResult:
        for referrals in self._referrals.values():
            for referral in referrals:
                if referral.id == referral_id and referral.status == "converted":
                    referral.reward_paid = True

                    logger.info(
                        "referral_reward_paid",
                        referral_id=str(referral_id),
                        reward_amount=referral.reward_amount,
                    )

                    return ReferralResult(success=True, referral=referral)

        return ReferralResult(success=False, error="Referral not found or not converted")

    async def get_referral_code(self, code: str) -> ReferralCode | None:
        return self._codes.get(code.upper())

    async def get_organization_codes(self, organization_id: UUID) -> list[ReferralCode]:
        return [c for c in self._codes.values() if c.owner_organization_id == organization_id]

    async def get_referrals_for_code(self, code_id: UUID) -> list[Referral]:
        return self._referrals.get(code_id, [])

    async def get_referral_stats(self, organization_id: UUID) -> dict[str, Any]:
        codes = await self.get_organization_codes(organization_id)
        total_referrals = 0
        converted_referrals = 0
        pending_rewards = 0
        paid_rewards = 0
        total_revenue = 0

        for code in codes:
            referrals = await self.get_referrals_for_code(code.id)
            total_referrals += len(referrals)
            for r in referrals:
                if r.status == "converted":
                    converted_referrals += 1
                    if r.reward_paid:
                        paid_rewards += r.reward_amount
                    else:
                        pending_rewards += r.reward_amount
            total_revenue += code.total_revenue_generated

        return {
            "total_codes": len(codes),
            "total_referrals": total_referrals,
            "converted_referrals": converted_referrals,
            "conversion_rate": (converted_referrals / total_referrals * 100)
            if total_referrals > 0
            else 0,
            "pending_rewards_cents": pending_rewards,
            "paid_rewards_cents": paid_rewards,
            "total_revenue_generated_cents": total_revenue,
        }


_referral_service: ReferralService | None = None


def get_referral_service(db: AsyncSession | None = None) -> ReferralService:
    global _referral_service
    if _referral_service is None or db is not None:
        _referral_service = ReferralService(db)
    return _referral_service
