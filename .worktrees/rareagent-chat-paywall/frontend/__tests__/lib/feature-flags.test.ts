import {
  isFeatureEnabled,
  getEnabledFeatures,
  FEATURE_FLAGS,
  type FeatureFlagKey,
} from '@/lib/feature-flags';

describe('Feature Flags', () => {
  describe('isFeatureEnabled', () => {
    it('returns default value for simple flags', () => {
      // dark-mode has defaultValue: true
      expect(isFeatureEnabled('dark-mode')).toBe(true);
    });

    it('returns false for unknown flags', () => {
      // @ts-expect-error Testing unknown flag
      expect(isFeatureEnabled('unknown-flag')).toBe(false);
    });

    it('enables flag for specific users', () => {
      const flag = FEATURE_FLAGS['advanced-analytics'];
      // Temporarily add a user to enabledForUsers
      const originalEnabledForUsers = flag.enabledForUsers;
      flag.enabledForUsers = ['user-123'];

      expect(isFeatureEnabled('advanced-analytics', { userId: 'user-123' })).toBe(true);
      expect(isFeatureEnabled('advanced-analytics', { userId: 'user-456' })).toBe(false);

      // Restore original
      flag.enabledForUsers = originalEnabledForUsers;
    });

    it('handles percentage rollout deterministically', () => {
      // Same user should always get same result
      const result1 = isFeatureEnabled('ai-triage-v2', { userId: 'consistent-user' });
      const result2 = isFeatureEnabled('ai-triage-v2', { userId: 'consistent-user' });
      expect(result1).toBe(result2);
    });

    it('enables flag for specific organizations', () => {
      const flag = FEATURE_FLAGS['advanced-analytics'];
      const originalEnabledForOrgs = flag.enabledForOrgs;
      flag.enabledForOrgs = ['org-abc'];

      expect(isFeatureEnabled('advanced-analytics', { organizationId: 'org-abc' })).toBe(true);
      expect(isFeatureEnabled('advanced-analytics', { organizationId: 'org-xyz' })).toBe(false);

      flag.enabledForOrgs = originalEnabledForOrgs;
    });
  });

  describe('getEnabledFeatures', () => {
    it('returns array of enabled feature keys', () => {
      const enabled = getEnabledFeatures();
      expect(Array.isArray(enabled)).toBe(true);
      expect(enabled.every((key) => key in FEATURE_FLAGS)).toBe(true);
    });

    it('includes dark-mode by default', () => {
      const enabled = getEnabledFeatures();
      expect(enabled).toContain('dark-mode');
    });
  });

  describe('FEATURE_FLAGS configuration', () => {
    it('has all required fields for each flag', () => {
      Object.entries(FEATURE_FLAGS).forEach(([key, flag]) => {
        expect(flag.id).toBe(key);
        expect(typeof flag.description).toBe('string');
        expect(flag.description.length).toBeGreaterThan(0);
        expect(typeof flag.defaultValue).toBe('boolean');
      });
    });

    it('has valid percentage values', () => {
      Object.values(FEATURE_FLAGS).forEach((flag) => {
        if (flag.percentage !== undefined) {
          expect(flag.percentage).toBeGreaterThanOrEqual(0);
          expect(flag.percentage).toBeLessThanOrEqual(100);
        }
      });
    });
  });
});
