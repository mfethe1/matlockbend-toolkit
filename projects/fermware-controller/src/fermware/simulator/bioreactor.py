"""Bioreactor simulator with realistic process dynamics.

Simulates a fed-batch fermentation with:
- Mass balances for biomass, substrate, DO
- pH dynamics from metabolism
- Control responses (agitation cascade, acid/base)
- Realistic noise and disturbances
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional
import math
import random

from .kinetics import MonodKinetics, EColi


@dataclass
class BioreactorState:
    """Current state of the bioreactor."""
    
    timestamp: datetime
    
    # Process variables (PV)
    ph: float = 7.0
    dissolved_oxygen: float = 30.0  # % saturation
    temperature: float = 37.0       # °C
    
    # Controlled variables
    agitation: float = 400.0        # RPM
    airflow: float = 1.0            # vvm
    
    # Calculated values
    biomass: float = 0.1            # g/L (OD600 * 0.36 typical)
    substrate: float = 20.0         # g/L
    volume: float = 1.0             # L
    
    # Rates
    our: float = 0.0                # mmol/L/h
    cer: float = 0.0                # mmol/L/h
    
    # Feed
    feed_rate: float = 0.0          # L/h
    feed_concentration: float = 500.0  # g/L glucose
    
    # Phase tracking
    phase: str = "lag"
    batch_age_hours: float = 0.0


@dataclass
class ControllerSetpoints:
    """Setpoints for controllers."""
    
    ph_setpoint: float = 7.0
    do_setpoint: float = 30.0       # % saturation
    temp_setpoint: float = 37.0
    
    # Limits (safety bounds)
    ph_min: float = 6.0
    ph_max: float = 8.0
    do_min: float = 10.0
    agitation_min: float = 100.0
    agitation_max: float = 1200.0


class BioreactorSimulator:
    """
    Simulates a fed-batch fermentation process.
    
    Generates realistic OPC-like data for testing control systems.
    """
    
    def __init__(
        self,
        kinetics: Optional[MonodKinetics] = None,
        initial_state: Optional[BioreactorState] = None,
        setpoints: Optional[ControllerSetpoints] = None,
        dt_seconds: float = 1.0,
        rng: Optional[random.Random] = None,
    ):
        self.kinetics = kinetics or EColi()
        self.state = initial_state or BioreactorState(timestamp=datetime.now())
        self.setpoints = setpoints or ControllerSetpoints()
        self.dt = dt_seconds / 3600.0  # Convert to hours for kinetics
        self.rng = rng or random.Random()
        
        # Controller states (for PID)
        self._do_integral = 0.0
        self._do_last_error = 0.0
        self._ph_integral = 0.0
        
        # Noise parameters
        self.noise_level = 0.02  # 2% noise on measurements
    
    def _add_noise(
        self,
        value: float,
        level: Optional[float] = None,
        *,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None,
    ) -> float:
        """Add realistic measurement noise, with optional physical bounds."""
        noise = level if level is not None else self.noise_level
        noisy = value * (1.0 + self.rng.gauss(0, noise))
        if min_value is not None:
            noisy = max(min_value, noisy)
        if max_value is not None:
            noisy = min(max_value, noisy)
        return noisy
    
    def _do_cascade_control(self) -> float:
        """
        PID cascade control for DO via agitation.
        
        Returns new agitation setpoint.
        """
        sp = self.setpoints
        error = sp.do_setpoint - self.state.dissolved_oxygen
        
        # PID gains (tuned for typical bioreactor)
        Kp = 10.0
        Ki = 0.5
        Kd = 1.0
        
        # Update integral (with anti-windup)
        self._do_integral += error * self.dt
        self._do_integral = max(-50, min(50, self._do_integral))
        
        # Derivative
        derivative = (error - self._do_last_error) / self.dt if self.dt > 0 else 0
        self._do_last_error = error
        
        # PID output
        output = Kp * error + Ki * self._do_integral + Kd * derivative
        
        # Apply to agitation
        new_agitation = self.state.agitation + output
        
        # Clamp to limits
        return max(sp.agitation_min, min(sp.agitation_max, new_agitation))
    
    def _ph_control(self) -> tuple[float, float]:
        """
        pH control via acid/base addition.
        
        Returns (acid_rate, base_rate) in mL/h.
        """
        sp = self.setpoints
        error = sp.ph_setpoint - self.state.ph
        
        acid_rate = 0.0
        base_rate = 0.0
        
        # Dead band to prevent oscillation
        dead_band = 0.05
        
        if error > dead_band:
            # pH too low, add base
            base_rate = min(10.0, abs(error) * 5.0)  # Max 10 mL/h
        elif error < -dead_band:
            # pH too high, add acid
            acid_rate = min(10.0, abs(error) * 5.0)
        
        return acid_rate, base_rate
    
    def _update_phase(self):
        """Update growth phase based on conditions."""
        s = self.state
        
        if s.batch_age_hours < 1.0:
            s.phase = "lag"
        elif s.substrate < 0.5:
            s.phase = "stationary"
        elif s.biomass > 50.0:
            s.phase = "stationary"
        else:
            s.phase = "exponential"
    
    def step(self) -> BioreactorState:
        """
        Advance simulation by one time step.
        
        Returns updated state.
        """
        s = self.state
        k = self.kinetics
        sp = self.setpoints
        
        # Calculate growth rate
        mu = k.growth_rate(
            substrate=s.substrate,
            dissolved_oxygen=s.dissolved_oxygen,
            ph=s.ph,
            temperature=s.temperature,
        )
        
        # Calculate rates
        s.our = k.oxygen_uptake(mu, s.biomass)
        s.cer = k.co2_evolution(mu, s.biomass)
        substrate_uptake = k.substrate_uptake(mu, s.biomass)
        
        # Mass balances
        dX = mu * s.biomass * self.dt  # Biomass growth
        dS = -substrate_uptake * self.dt  # Substrate consumption
        
        # Feed addition (if active)
        if s.feed_rate > 0:
            feed_volume = s.feed_rate * self.dt
            feed_substrate = feed_volume * s.feed_concentration / s.volume
            dS += feed_substrate
            s.volume += feed_volume
        
        # Update biomass and substrate
        s.biomass = max(0, s.biomass + dX)
        s.substrate = max(0, s.substrate + dS)
        
        # DO dynamics (simplified oxygen transfer)
        kLa = 100.0 + (s.agitation - 400) * 0.2  # kLa increases with agitation
        do_star = 100.0  # Saturation at 100%
        do_transfer = kLa * (do_star - s.dissolved_oxygen) * self.dt
        do_consumption = s.our * 0.1 * self.dt  # Convert to % sat
        s.dissolved_oxygen = max(0, min(100, s.dissolved_oxygen + do_transfer - do_consumption))
        
        # pH dynamics (simplified)
        # Metabolism produces acid, reducing pH
        ph_drift = -s.cer * 0.0005 * self.dt  # CO2 acidifies
        acid_rate, base_rate = self._ph_control()
        ph_correction = (base_rate - acid_rate) * 0.01 * self.dt
        s.ph = max(sp.ph_min, min(sp.ph_max, s.ph + ph_drift + ph_correction))
        
        # Control actions
        s.agitation = self._do_cascade_control()
        
        # Temperature control (assume perfect)
        s.temperature = sp.temp_setpoint + self.rng.gauss(0, 0.1)
        
        # Update time
        s.batch_age_hours += self.dt
        s.timestamp += timedelta(seconds=self.dt * 3600)
        
        # Update phase
        self._update_phase()
        
        return s
    
    def get_opc_tags(self) -> dict:
        """
        Return current state as OPC-like tag dictionary.
        
        Includes realistic measurement noise.
        """
        s = self.state
        
        return {
            # Process variables (with noise)
            "PV.pH": self._add_noise(s.ph, 0.01, min_value=0.0, max_value=14.0),
            "PV.DO": self._add_noise(s.dissolved_oxygen, 0.02, min_value=0.0, max_value=100.0),
            "PV.Temperature": self._add_noise(s.temperature, 0.005, min_value=0.0, max_value=100.0),
            "PV.Agitation": self._add_noise(s.agitation, 0.01, min_value=0.0, max_value=2000.0),
            "PV.Airflow": self._add_noise(s.airflow, 0.02, min_value=0.0, max_value=20.0),
            
            # Calculated values
            "CALC.Biomass": self._add_noise(s.biomass, 0.05, min_value=0.0),
            "CALC.Substrate": self._add_noise(s.substrate, 0.03, min_value=0.0),
            "CALC.OUR": self._add_noise(s.our, 0.03, min_value=0.0),
            "CALC.CER": self._add_noise(s.cer, 0.03, min_value=0.0),
            "CALC.RQ": self._add_noise(s.cer / s.our if s.our > 0 else 0, 0.05, min_value=0.0, max_value=5.0),
            
            # Status
            "STATUS.Volume": s.volume,
            "STATUS.Phase": s.phase,
            "STATUS.BatchAge": s.batch_age_hours,
            
            # Setpoints
            "SP.pH": self.setpoints.ph_setpoint,
            "SP.DO": self.setpoints.do_setpoint,
            "SP.Temperature": self.setpoints.temp_setpoint,
            
            # Timestamp
            "Timestamp": s.timestamp.isoformat(),
        }
    
    def set_setpoint(self, tag: str, value: float) -> bool:
        """
        Set a setpoint value.
        
        Returns True if successful.
        """
        sp = self.setpoints
        
        setpoint_map = {
            "SP.pH": ("ph_setpoint", sp.ph_min, sp.ph_max),
            "SP.DO": ("do_setpoint", sp.do_min, 100.0),
            "SP.Temperature": ("temp_setpoint", 20.0, 42.0),
        }
        
        if tag not in setpoint_map:
            return False
        
        attr, min_val, max_val = setpoint_map[tag]
        
        # Safety bounds check
        if not (min_val <= value <= max_val):
            return False
        
        setattr(sp, attr, value)
        return True


def run_simulation(duration_hours: float = 24.0, dt_seconds: float = 10.0):
    """Run a complete fermentation simulation."""
    sim = BioreactorSimulator(dt_seconds=dt_seconds)
    
    steps = int(duration_hours * 3600 / dt_seconds)
    history = []
    
    for _ in range(steps):
        sim.step()
        history.append(sim.get_opc_tags())
    
    return history


if __name__ == "__main__":
    # Quick test
    import json
    
    history = run_simulation(duration_hours=2.0, dt_seconds=60.0)
    
    print(f"Simulated {len(history)} data points")
    print("\nInitial state:")
    print(json.dumps(history[0], indent=2, default=str))
    print("\nFinal state:")
    print(json.dumps(history[-1], indent=2, default=str))
