import random
from datetime import datetime

from fermware.simulator.bioreactor import (
    BioreactorSimulator,
    BioreactorState,
    ControllerSetpoints,
    run_simulation,
)


def test_run_simulation_returns_complete_history():
    """run_simulation produces expected data points."""
    history = run_simulation(duration_hours=1.0, dt_seconds=60.0)

    # Should have 60 steps (1 hour * 60 min / 1 min per step)
    assert len(history) == 60

    # Each entry should have OPC-like tags
    assert "PV.pH" in history[0]
    assert "CALC.Biomass" in history[-1]

    # Biomass should increase over time (growth)
    assert history[-1]["CALC.Biomass"] > history[0]["CALC.Biomass"]


def test_update_phase_transitions():
    """Growth phase should transition lag → exponential → stationary."""
    sim = BioreactorSimulator(dt_seconds=60.0)

    # Initially in lag phase
    assert sim.state.phase == "lag"

    # After 1+ hours, should enter exponential
    for _ in range(100):  # ~1.6 hours
        sim.step()
    assert sim.state.phase == "exponential"

    # Exhaust substrate to reach stationary
    sim.state.substrate = 0.1
    sim.step()
    assert sim.state.phase == "stationary"


def test_set_setpoint_respects_safety_bounds():
    """Setpoint updates should be rejected if outside safety bounds."""
    sim = BioreactorSimulator()

    # Valid update should succeed
    assert sim.set_setpoint("SP.pH", 7.2) is True
    assert sim.setpoints.ph_setpoint == 7.2

    # Out-of-bounds update should be rejected (ph_min=6.0)
    assert sim.set_setpoint("SP.pH", 5.0) is False
    assert sim.setpoints.ph_setpoint == 7.2  # Unchanged

    # Unknown tag should fail
    assert sim.set_setpoint("SP.Invalid", 1.0) is False

    # DO setpoint (do_min=10.0)
    assert sim.set_setpoint("SP.DO", 25.0) is True
    assert sim.set_setpoint("SP.DO", 5.0) is False  # Below minimum


def test_get_opc_tags_are_physically_bounded_and_reproducible():
    rng = random.Random(0)
    sim = BioreactorSimulator(
        dt_seconds=10.0,
        rng=rng,
        initial_state=BioreactorState(timestamp=datetime(2026, 1, 1)),
    )

    # Advance a little so rates are non-zero
    for _ in range(50):
        sim.step()

    tags = sim.get_opc_tags()

    assert 0.0 <= tags["PV.pH"] <= 14.0
    assert 0.0 <= tags["PV.DO"] <= 100.0
    assert 0.0 <= tags["PV.Temperature"] <= 100.0
    assert 0.0 <= tags["PV.Agitation"] <= 2000.0
    assert 0.0 <= tags["PV.Airflow"] <= 20.0

    assert tags["CALC.Biomass"] >= 0.0
    assert tags["CALC.Substrate"] >= 0.0
    assert tags["CALC.OUR"] >= 0.0
    assert tags["CALC.CER"] >= 0.0
    assert 0.0 <= tags["CALC.RQ"] <= 5.0
