"""Tests for premium feature gating."""

import pytest

from jiraflow.billing.models import PlanType
from jiraflow.billing.premium import (
    FeatureCheckResult,
    PremiumFeature,
    PremiumFeaturesService,
    check_feature_access,
    get_available_features,
    get_upgrade_features,
    is_feature_enabled_for_plan,
)


class TestFeatureAccess:
    def test_free_plan_has_basic_features(self):
        result = check_feature_access(PremiumFeature.API_ACCESS, PlanType.FREE)
        assert result.allowed is True

        result = check_feature_access(PremiumFeature.WEBHOOKS, PlanType.FREE)
        assert result.allowed is True

    def test_free_plan_cannot_access_premium_features(self):
        result = check_feature_access(PremiumFeature.AI_AUTO_DISPATCH, PlanType.FREE)
        assert result.allowed is False
        assert result.required_plan == "starter"

        result = check_feature_access(PremiumFeature.SSO_ENABLED, PlanType.FREE)
        assert result.allowed is False
        assert result.required_plan == "team"

    def test_starter_plan_has_auto_dispatch(self):
        result = check_feature_access(PremiumFeature.AI_AUTO_DISPATCH, PlanType.STARTER)
        assert result.allowed is True

        result = check_feature_access(PremiumFeature.CUSTOM_WORKFLOWS, PlanType.STARTER)
        assert result.allowed is True

    def test_starter_plan_cannot_access_team_features(self):
        result = check_feature_access(PremiumFeature.SSO_ENABLED, PlanType.STARTER)
        assert result.allowed is False

        result = check_feature_access(PremiumFeature.AI_PROJECT_CONTROLS, PlanType.STARTER)
        assert result.allowed is False

    def test_pro_plan_has_audit_logs(self):
        result = check_feature_access(PremiumFeature.AUDIT_LOGS, PlanType.PRO)
        assert result.allowed is True

        result = check_feature_access(PremiumFeature.PRIORITY_SUPPORT, PlanType.PRO)
        assert result.allowed is True

    def test_team_plan_has_sso(self):
        result = check_feature_access(PremiumFeature.SSO_ENABLED, PlanType.TEAM)
        assert result.allowed is True

        result = check_feature_access(PremiumFeature.AI_PROJECT_CONTROLS, PlanType.TEAM)
        assert result.allowed is True

    def test_enterprise_has_all_features(self):
        for feature in PremiumFeature:
            result = check_feature_access(feature, PlanType.ENTERPRISE)
            assert result.allowed is True


class TestFeatureHelpers:
    def test_is_feature_enabled_for_plan(self):
        assert is_feature_enabled_for_plan(PremiumFeature.API_ACCESS, PlanType.FREE) is True
        assert is_feature_enabled_for_plan(PremiumFeature.SSO_ENABLED, PlanType.FREE) is False
        assert is_feature_enabled_for_plan(PremiumFeature.SSO_ENABLED, PlanType.TEAM) is True

    def test_get_available_features_free(self):
        features = get_available_features(PlanType.FREE)
        assert PremiumFeature.API_ACCESS in features
        assert PremiumFeature.WEBHOOKS in features
        assert PremiumFeature.SSO_ENABLED not in features

    def test_get_available_features_enterprise(self):
        features = get_available_features(PlanType.ENTERPRISE)
        assert len(features) == len(PremiumFeature)

    def test_get_upgrade_features(self):
        upgrade_features = get_upgrade_features(PlanType.FREE, PlanType.STARTER)
        assert PremiumFeature.AI_AUTO_DISPATCH in upgrade_features
        assert PremiumFeature.CUSTOM_WORKFLOWS in upgrade_features
        assert PremiumFeature.API_ACCESS not in upgrade_features

    def test_upgrade_from_starter_to_team(self):
        upgrade_features = get_upgrade_features(PlanType.STARTER, PlanType.TEAM)
        assert PremiumFeature.SSO_ENABLED in upgrade_features
        assert PremiumFeature.AI_PROJECT_CONTROLS in upgrade_features


class TestPremiumFeaturesService:
    @pytest.fixture
    def service(self):
        return PremiumFeaturesService()

    def test_check_access(self, service):
        result = service.check_access(PremiumFeature.SSO_ENABLED, PlanType.TEAM)
        assert result.allowed is True

        result = service.check_access(PremiumFeature.SSO_ENABLED, PlanType.FREE)
        assert result.allowed is False

    def test_get_available_features(self, service):
        features = service.get_available_features(PlanType.STARTER)
        assert "ai_auto_dispatch" in features
        assert "custom_workflows" in features

    def test_get_all_features_status(self, service):
        statuses = service.get_all_features_status(PlanType.STARTER)

        assert "ai_auto_dispatch" in statuses
        assert statuses["ai_auto_dispatch"]["enabled"] is True

        assert "sso_enabled" in statuses
        assert statuses["sso_enabled"]["enabled"] is False
        assert statuses["sso_enabled"]["required_plan"] == "team"

    def test_get_plan_features(self, service):
        features = service.get_plan_features(PlanType.TEAM)

        assert features["sso_enabled"] is True
        assert features["audit_logs"] is True
        assert features["ai_auto_dispatch"] is True


class TestFeatureCheckResult:
    def test_allowed_result_message(self):
        result = FeatureCheckResult(
            allowed=True,
            feature="sso_enabled",
            current_plan="team",
            message="Feature available",
        )
        assert result.allowed is True
        assert result.required_plan is None

    def test_blocked_result_has_required_plan(self):
        result = check_feature_access(PremiumFeature.SSO_ENABLED, PlanType.FREE)
        assert result.allowed is False
        assert result.required_plan is not None
        assert "team" in result.required_plan
