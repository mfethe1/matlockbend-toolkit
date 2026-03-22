-- Ensure each user can have at most one onboarding sample project.
CREATE UNIQUE INDEX IF NOT EXISTS ux_estimates_one_onboarding_sample_per_user
  ON public.estimates (user_id)
  WHERE (data->'meta'->>'isOnboardingSample') = 'true';
