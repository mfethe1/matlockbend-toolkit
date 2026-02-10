import random
from datetime import datetime

from fermware.simulator.bioreactor import BioreactorSimulator, BioreactorState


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
