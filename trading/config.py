"""
Trading Bot Configuration
Manages API keys and risk parameters
"""

import os
from dataclasses import dataclass, field


@dataclass
class TradingConfig:
    """Trading bot configuration and risk parameters"""

    # API keys can be overridden with environment variables for safer deploys.
    unusual_whales_api_key: str = field(
        default_factory=lambda: os.getenv(
            "UNUSUAL_WHALES_API_KEY", "86bbd090-a255-48dd-b70d-1dce74280e5a"
        )
    )
    massive_api_key: str = field(
        default_factory=lambda: os.getenv(
            "MASSIVE_API_KEY", "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"
        )
    )
    
    # Risk Management Guardrails (confirmed by Michael 07:14 EST)
    min_risk_per_position: int = 500   # $500-$5,000 range
    max_risk_per_position: int = 5000
    aggregate_open_risk: int = 15000   # $15,000 max
    max_risk_per_symbol: int = 7000    # Prevent concentration on a single ticker
    max_open_positions_per_symbol: int = 2  # Limit duplicate exposure per ticker
    max_open_positions_per_strategy: int = 3  # Avoid over-concentration in one strategy type
    max_risk_per_strategy: int = 9000  # Cap aggregate risk concentrated in one strategy type
    daily_kill_switch: int = -2000     # -$2,000 stop loss
    max_concurrent_positions: int = 5
    
    # Trading Parameters
    min_iv_rank: float = 50.0  # Minimum IV rank for high IV scanner
    min_option_volume: int = 100  # Minimum daily volume
    max_spread_width: float = 0.10  # Max 10% bid-ask spread
    min_credit_to_risk_ratio: float = 0.30  # Minimum premium/risk ratio for new proposals
    min_confirmation_score: float = 40.0  # Minimum whale-flow confirmation score
    min_days_before_earnings: int = 7  # Skip new trades close to earnings announcements
    
    # Agent Oversight
    require_approval: bool = True  # Agents approve trades before execution
    log_all_decisions: bool = True
    
    # API Endpoints
    unusual_whales_base_url: str = "https://api.unusualwhales.com/api"
    massive_base_url: str = "https://api.massive.com"
    
    # ORATS API
    orats_api_key: str = field(
        default_factory=lambda: os.getenv(
            "ORATS_API_KEY", "d45fad1e-06d6-4d76-85ab-b03b94666c95"
        )
    )
    orats_base_url: str = "https://api.orats.io/datav2"
    
    def validate(self) -> bool:
        """Validate configuration"""
        if not self.unusual_whales_api_key or len(self.unusual_whales_api_key) < 20:
            raise ValueError("Invalid UnusualWhales API key")
        if not self.massive_api_key or len(self.massive_api_key) < 20:
            raise ValueError("Invalid Massive.com API key")
        if self.min_risk_per_position <= 0:
            raise ValueError("Minimum risk per position must be positive")
        if self.min_risk_per_position > self.max_risk_per_position:
            raise ValueError("Minimum risk per position cannot exceed maximum risk")
        if self.max_risk_per_position > self.aggregate_open_risk:
            raise ValueError("Per-position risk exceeds aggregate limit")
        if self.max_risk_per_symbol < self.max_risk_per_position:
            raise ValueError("Per-symbol risk cap cannot be below per-position max risk")
        if self.max_risk_per_symbol > self.aggregate_open_risk:
            raise ValueError("Per-symbol risk cap cannot exceed aggregate open risk")
        if self.max_open_positions_per_symbol <= 0:
            raise ValueError("Max open positions per symbol must be positive")
        if self.max_open_positions_per_strategy <= 0:
            raise ValueError("Max open positions per strategy must be positive")
        if self.max_risk_per_strategy <= 0:
            raise ValueError("Max risk per strategy must be positive")
        if self.max_concurrent_positions <= 0:
            raise ValueError("Max concurrent positions must be positive")
        if self.max_open_positions_per_symbol > self.max_concurrent_positions:
            raise ValueError("Max open positions per symbol cannot exceed max concurrent positions")
        if self.max_open_positions_per_strategy > self.max_concurrent_positions:
            raise ValueError("Max open positions per strategy cannot exceed max concurrent positions")
        if self.max_risk_per_strategy < self.max_risk_per_position:
            raise ValueError("Per-strategy risk cap cannot be below per-position max risk")
        if self.max_risk_per_strategy > self.aggregate_open_risk:
            raise ValueError("Per-strategy risk cap cannot exceed aggregate open risk")
        if not 0 <= self.min_iv_rank <= 100:
            raise ValueError("Minimum IV rank must be between 0 and 100")
        if not 0 < self.max_spread_width <= 1:
            raise ValueError("Max spread width must be in (0, 1]")
        if not 0 < self.min_credit_to_risk_ratio <= 1:
            raise ValueError("Minimum credit/risk ratio must be in (0, 1]")
        if not 0 <= self.min_confirmation_score <= 100:
            raise ValueError("Minimum confirmation score must be between 0 and 100")
        if self.min_days_before_earnings < 0:
            raise ValueError("Minimum days before earnings must be non-negative")
        if self.daily_kill_switch >= 0:
            raise ValueError("Daily kill-switch must be negative")
        return True

# Global config instance
config = TradingConfig()
config.validate()
