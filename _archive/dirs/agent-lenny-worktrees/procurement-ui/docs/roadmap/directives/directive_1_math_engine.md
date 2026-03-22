# Directive 1: The Deterministic Math Engine

**Status:** PENDING
**Goal:** Remove stochastic math risk from the LLM. The LLM extracts dimensions; Python calculates cost.

## Directives for Coding Agent

1.  **System Override:** Remove all mathematical calculation responsibilities from the LLM prompts. The LLM’s only job is to return a strictly typed JSON payload extracting spatial dimensions and materials.
    *   Example Payload: `{"item": "sidewalk", "length_lf": 1000, "width_ft": 4, "thickness_inches": 6, "material_spec": "3000_PSI"}`
2.  **Microservice:** Build a rigid Python backend microservice.
    *   Input: The JSON payload.
    *   Logic:
        *   Convert inches to feet.
        *   Calculate Cubic Feet -> Cubic Yards (divide by 27).
        *   Apply `waste_factor` parameter (pulled from `company_settings` Supabase table).
        *   Return calculated cost.
3.  **Validation:** If the LLM payload is missing a critical variable (like `thickness`), the backend must throw a `MissingDimensionError` and trigger a frontend UI alert forcing the human estimator to manually input the depth before the calculation proceeds.
