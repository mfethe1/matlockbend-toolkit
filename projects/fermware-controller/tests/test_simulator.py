from __future__ import annotations

from datetime import datetime
import random

from fermware.simulator.bioreactor import (
    BioreactorSimulator,
    BioreactorState,
)


def test_set_setpoint_honors_bounds() -> None:
    sim = BioreactorSimulator(
        initial_state=BioreactorState(timestamp=datetime(2026, 1, 1, 0, 0, 0)),
        rng=random.Random(0),
        dt_seconds=10.0,
    )

    # Valid setpoints
    assert sim.set_setpoint("SP.pH", 7.2) is True
    assert sim.setpoints.ph_setpoint == 7.2

    # Out of bounds should fail and not update
    assert sim.set_setpoint("SP.pH", 99.0) is False
    assert sim.setpoints.ph_setpoint == 7.2

    # Unknown tags should fail
    assert sim.set_setpoint("SP.NotAThing", 1.0) is False


def test_deterministic_outputs_with_seed() -> None:
    """Given the same seed + initial state, the simulator should be reproducible."""

    def run(seed: int) -> list[dict]:
        sim = BioreactorSimulator(
            initial_state=BioreactorState(timestamp=datetime(2026, 1, 1, 0, 0, 0)),
            rng=random.Random(seed),
            dt_seconds=10.0,
        )
        out: list[dict] = []
        for _ in range(5):
            sim.step()
            out.append(sim.get_opc_tags())
        return out

    a = run(123)
    b = run(123)
    c = run(456)

    assert a == b
    assert a != c
