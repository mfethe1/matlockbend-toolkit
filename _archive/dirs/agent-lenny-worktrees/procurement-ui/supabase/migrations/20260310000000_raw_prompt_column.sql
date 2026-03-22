-- Add raw_prompt column to capture the exact text prompt entered by users
ALTER TABLE estimates ADD COLUMN IF NOT EXISTS raw_prompt TEXT;
