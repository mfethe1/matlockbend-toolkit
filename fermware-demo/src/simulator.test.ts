import { describe, expect, it } from 'vitest';

import {
  createDefaultSetpoints,
  createInitialState,
  generateBatchProfile,
  simulateStep,
  type ControlSetpoints,
} from './simulator';

// Deterministic RNG for tests
const rng = () => 0.5;

describe('fermentation simulator', () => {
  it("generateBatchProfile does not mutate caller's setpoints", () => {
    const setpoints: ControlSetpoints = createDefaultSetpoints();
    const before = { ...setpoints };

    // Ensure it can run and returns a non-empty profile
    const profile = generateBatchProfile(1, setpoints, rng);
    expect(profile.length).toBeGreaterThan(0);

    // Critical: caller object should be unchanged
    expect(setpoints).toEqual(before);
  });

  it('simulateStep advances time and keeps key state variables within physical bounds', () => {
    const setpoints = createDefaultSetpoints();
    const state = createInitialState();

    const next = simulateStep(state, setpoints, 0.1, rng);

    expect(next.time).toBeCloseTo(state.time + 0.1, 6);

    // Bounds enforced by clamp()
    expect(next.temperature).toBeGreaterThanOrEqual(20);
    expect(next.temperature).toBeLessThanOrEqual(45);

    expect(next.pH).toBeGreaterThanOrEqual(6);
    expect(next.pH).toBeLessThanOrEqual(8);

    expect(next.dissolvedOxygen).toBeGreaterThanOrEqual(0);
    expect(next.dissolvedOxygen).toBeLessThanOrEqual(100);

    // Non-negative concentrations/titers
    expect(next.glucose).toBeGreaterThanOrEqual(0);
    expect(next.acetate).toBeGreaterThanOrEqual(0);
    expect(next.productTiter).toBeGreaterThanOrEqual(0);

    // Positive volume/biomass
    expect(next.volume).toBeGreaterThan(0);
    expect(next.biomass).toBeGreaterThan(0);

    // OUR/CER units sanity check (mmol/L/h scale)
    expect(next.oxygenUptakeRate).toBeGreaterThan(0.5);
    expect(next.oxygenUptakeRate).toBeLessThan(50);

    // With deterministic rng()=0.5, CER==OUR and RQ==1
    expect(next.carbonDioxideEvolution).toBeCloseTo(next.oxygenUptakeRate, 6);
    expect(next.respiratoryQuotient).toBeCloseTo(1.0, 6);
  });

  it('computes RQ correctly even when OUR is < 1 mmol/L/h', () => {
    const setpoints = createDefaultSetpoints();
    const state = createInitialState();

    // Make OUR small but non-zero
    state.biomass = 0.02;

    const next = simulateStep(state, setpoints, 0.1, rng);

    expect(next.oxygenUptakeRate).toBeGreaterThan(0);
    expect(next.oxygenUptakeRate).toBeLessThan(1);

    // With deterministic rng()=0.5, CER==OUR so RQ must still be 1
    expect(next.carbonDioxideEvolution).toBeCloseTo(next.oxygenUptakeRate, 6);
    expect(next.respiratoryQuotient).toBeCloseTo(1.0, 6);
  });

  it('applies induction growth penalty based on time even if setpoints.induced is false', () => {
    const setpoints = createDefaultSetpoints();

    // Put the system just after induction time, but do NOT mutate setpoints.induced.
    const state = createInitialState();
    state.time = setpoints.inductionTime + 0.01;

    const nextTimeBased = simulateStep(state, setpoints, 0.1, rng);
    const nextExplicitInduced = simulateStep(state, { ...setpoints, induced: true }, 0.1, rng);

    // If induction is derived from time correctly, these should match closely.
    expect(nextTimeBased.biomass).toBeCloseTo(nextExplicitInduced.biomass, 10);
  });
});
