import math

import pytest

from fermware.simulator.kinetics import CHO, EColi, KineticParameters


def test_growth_rate_zero_when_no_substrate_or_o2():
    model = EColi()
    # no substrate
    assert model.growth_rate(substrate=0.0, dissolved_oxygen=100.0, ph=7.0, temperature=37.0) == 0.0
    # no oxygen
    assert model.growth_rate(substrate=10.0, dissolved_oxygen=0.0, ph=7.0, temperature=37.0) == 0.0


def test_growth_rate_within_bounds_and_environmental_inhibition():
    model = EColi()

    mu_opt = model.growth_rate(substrate=10.0, dissolved_oxygen=100.0, ph=7.0, temperature=37.0)
    assert 0.0 < mu_opt <= model.params.mu_max

    mu_low_ph = model.growth_rate(substrate=10.0, dissolved_oxygen=100.0, ph=5.5, temperature=37.0)
    mu_low_temp = model.growth_rate(
        substrate=10.0, dissolved_oxygen=100.0, ph=7.0, temperature=30.0
    )

    assert mu_low_ph < mu_opt
    assert mu_low_temp < mu_opt


def test_uptake_rates_zero_when_no_biomass():
    model = CHO()
    mu = model.growth_rate(substrate=5.0, dissolved_oxygen=80.0, ph=7.2, temperature=37.0)

    assert model.substrate_uptake(growth_rate=mu, biomass=0.0) == 0.0
    assert model.oxygen_uptake(growth_rate=mu, biomass=-1.0) == 0.0
    assert model.co2_evolution(growth_rate=mu, biomass=0.0) == 0.0


def test_oxygen_and_co2_scale_with_activity():
    model = EColi()
    p = model.params

    # Construct two growth rates: half-max and full-max
    mu_half = 0.5 * p.mu_max
    mu_full = 1.0 * p.mu_max
    biomass = 2.0

    our_half = model.oxygen_uptake(growth_rate=mu_half, biomass=biomass)
    our_full = model.oxygen_uptake(growth_rate=mu_full, biomass=biomass)

    cer_half = model.co2_evolution(growth_rate=mu_half, biomass=biomass)
    cer_full = model.co2_evolution(growth_rate=mu_full, biomass=biomass)

    assert math.isclose(our_full, p.qo2_max * biomass, rel_tol=1e-9)
    assert math.isclose(cer_full, p.qco2_max * biomass, rel_tol=1e-9)

    assert math.isclose(our_half, 0.5 * p.qo2_max * biomass, rel_tol=1e-9)
    assert math.isclose(cer_half, 0.5 * p.qco2_max * biomass, rel_tol=1e-9)


def test_kinetic_parameters_validate_positive_fields():
    with pytest.raises(ValueError):
        KineticParameters(
            mu_max=-0.1,
            Ks=0.01,
            Yxs=0.5,
            Yxo=0.02,
            ms=0.05,
            Ko=10.0,
            ph_opt=7.0,
            ph_range=0.5,
            temp_opt=37.0,
            temp_range=2.0,
            qo2_max=15.0,
            qco2_max=18.0,
        )
