"""Microbial kinetics models for fermentation simulation.

Based on literature values for E. coli and CHO cells.
References:
- Shuler & Kargi, Bioprocess Engineering
- Various papers on E. coli K-12 kinetics
"""

import math
from dataclasses import dataclass
from typing import Protocol


@dataclass
class KineticParameters:
    """Parameters for microbial growth kinetics.

    We validate these at construction time to avoid silent nonsense (negative
    yields/rates) propagating into simulations.
    """

    # Monod parameters
    mu_max: float  # Maximum specific growth rate (1/h)
    Ks: float  # Substrate saturation constant (g/L)

    # Yield coefficients
    Yxs: float  # Biomass yield on substrate (g cells / g substrate)
    Yxo: float  # Biomass yield on oxygen (g cells / mol O2)

    # Maintenance
    ms: float  # Maintenance coefficient (g substrate / g cells / h)

    # Oxygen kinetics
    Ko: float  # Oxygen saturation constant (% saturation)

    # pH effects (optimal range)
    ph_opt: float  # Optimal pH
    ph_range: float  # Tolerance range (+/-)

    # Temperature effects
    temp_opt: float  # Optimal temperature (°C)
    temp_range: float  # Tolerance range (+/-)

    # Respiration
    qo2_max: float  # Max specific O2 uptake rate (mmol/g/h)
    qco2_max: float  # Max specific CO2 evolution rate (mmol/g/h)

    def __post_init__(self) -> None:
        _must_be_positive = {
            "mu_max": self.mu_max,
            "Ks": self.Ks,
            "Yxs": self.Yxs,
            "Yxo": self.Yxo,
            "ms": self.ms,
            "Ko": self.Ko,
            "ph_range": self.ph_range,
            "temp_range": self.temp_range,
            "qo2_max": self.qo2_max,
            "qco2_max": self.qco2_max,
        }
        bad = {k: v for k, v in _must_be_positive.items() if v <= 0}
        if bad:
            parts = ", ".join(f"{k}={v!r}" for k, v in sorted(bad.items()))
            raise ValueError(f"KineticParameters must be > 0 ({parts})")


class KineticsModel(Protocol):
    """Protocol for kinetics models."""
    
    def growth_rate(
        self,
        substrate: float,
        dissolved_oxygen: float,
        ph: float,
        temperature: float,
    ) -> float:
        """Calculate specific growth rate (1/h)."""
        ...
    
    def substrate_uptake(self, growth_rate: float, biomass: float) -> float:
        """Calculate substrate uptake rate (g/L/h)."""
        ...
    
    def oxygen_uptake(self, growth_rate: float, biomass: float) -> float:
        """Calculate oxygen uptake rate (mmol/L/h)."""
        ...
    
    def co2_evolution(self, growth_rate: float, biomass: float) -> float:
        """Calculate CO2 evolution rate (mmol/L/h)."""
        ...


class MonodKinetics:
    """Monod kinetics with environmental corrections."""
    
    def __init__(self, params: KineticParameters):
        self.params = params
    
    def _ph_factor(self, ph: float) -> float:
        """Calculate pH inhibition factor (0-1)."""
        p = self.params
        deviation = abs(ph - p.ph_opt)
        if deviation <= p.ph_range:
            return 1.0
        else:
            # Gaussian-like decline outside optimal range
            excess = deviation - p.ph_range
            return math.exp(-2.0 * excess**2)
    
    def _temp_factor(self, temperature: float) -> float:
        """Calculate temperature effect factor (0-1)."""
        p = self.params
        deviation = abs(temperature - p.temp_opt)
        if deviation <= p.temp_range:
            return 1.0
        else:
            excess = deviation - p.temp_range
            return math.exp(-0.5 * excess**2)
    
    def growth_rate(
        self,
        substrate: float,
        dissolved_oxygen: float,
        ph: float,
        temperature: float,
    ) -> float:
        """
        Calculate specific growth rate using Monod kinetics.
        
        μ = μ_max * S/(Ks+S) * O2/(Ko+O2) * f(pH) * f(T)
        
        Args:
            substrate: Substrate concentration (g/L)
            dissolved_oxygen: DO (% saturation)
            ph: Current pH
            temperature: Current temperature (°C)
        
        Returns:
            Specific growth rate (1/h)
        """
        p = self.params
        
        # Monod terms
        substrate_term = substrate / (p.Ks + substrate) if substrate > 0 else 0
        oxygen_term = dissolved_oxygen / (p.Ko + dissolved_oxygen) if dissolved_oxygen > 0 else 0
        
        # Environmental factors
        ph_factor = self._ph_factor(ph)
        temp_factor = self._temp_factor(temperature)
        
        return p.mu_max * substrate_term * oxygen_term * ph_factor * temp_factor
    
    def substrate_uptake(self, growth_rate: float, biomass: float) -> float:
        """
        Calculate substrate uptake rate.
        
        qs = μ/Yxs + ms
        
        Returns:
            Substrate uptake rate (g/L/h)
        """
        p = self.params
        if biomass <= 0:
            return 0.0
        
        qs = growth_rate / p.Yxs + p.ms
        return qs * biomass
    
    def oxygen_uptake(self, growth_rate: float, biomass: float) -> float:
        """
        Calculate oxygen uptake rate (OUR).
        
        Returns:
            OUR (mmol/L/h)
        """
        p = self.params
        if biomass <= 0:
            return 0.0
        
        # Scaled by growth rate relative to max
        activity = growth_rate / p.mu_max if p.mu_max > 0 else 0
        qo2 = p.qo2_max * activity
        return qo2 * biomass
    
    def co2_evolution(self, growth_rate: float, biomass: float) -> float:
        """
        Calculate CO2 evolution rate (CER).
        
        Returns:
            CER (mmol/L/h)
        """
        p = self.params
        if biomass <= 0:
            return 0.0
        
        activity = growth_rate / p.mu_max if p.mu_max > 0 else 0
        qco2 = p.qco2_max * activity
        return qco2 * biomass


# Pre-configured organism models

def EColi() -> MonodKinetics:
    """E. coli K-12 kinetics (glucose minimal medium)."""
    params = KineticParameters(
        mu_max=0.7,      # 1/h (typical for E. coli on glucose)
        Ks=0.01,         # g/L (glucose saturation constant)
        Yxs=0.5,         # g cells / g glucose
        Yxo=0.02,        # g cells / mol O2
        ms=0.05,         # g glucose / g cells / h
        Ko=10.0,         # % saturation
        ph_opt=7.0,
        ph_range=0.5,
        temp_opt=37.0,
        temp_range=2.0,
        qo2_max=15.0,    # mmol/g/h
        qco2_max=18.0,   # mmol/g/h (RQ ~1.2 for glucose)
    )
    return MonodKinetics(params)


def CHO() -> MonodKinetics:
    """CHO cell kinetics (mammalian, slower growth)."""
    params = KineticParameters(
        mu_max=0.03,     # 1/h (much slower than bacteria)
        Ks=0.1,          # g/L
        Yxs=0.3,         # Lower yield
        Yxo=0.01,
        ms=0.02,
        Ko=5.0,          # More sensitive to low DO
        ph_opt=7.2,
        ph_range=0.3,    # Narrower pH tolerance
        temp_opt=37.0,
        temp_range=1.0,  # Narrower temp tolerance
        qo2_max=5.0,
        qco2_max=4.0,    # RQ ~0.8
    )
    return MonodKinetics(params)
