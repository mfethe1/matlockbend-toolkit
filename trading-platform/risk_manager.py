"""
Risk Management System
Enforces guardrails and position limits
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional, Any
from enum import Enum
import json
import math
from json import JSONDecodeError
from pathlib import Path
import os
import tempfile

class PositionStatus(Enum):
    OPEN = "open"
    CLOSED = "closed"
    PENDING = "pending"

@dataclass
class Position:
    """Trading position"""
    symbol: str
    strategy: str  # "iron_condor", "credit_spread", etc.
    entry_time: datetime
    risk_amount: float
    premium_collected: float
    status: PositionStatus
    position_id: str
    
    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "strategy": self.strategy,
            "entry_time": self.entry_time.isoformat(),
            "risk_amount": self.risk_amount,
            "premium_collected": self.premium_collected,
            "status": self.status.value,
            "position_id": self.position_id
        }

class RiskManager:
    """Manages risk limits and position tracking"""
    
    def __init__(self, config):
        self.config = config
        self.positions: List[Position] = []
        self.daily_pnl: float = 0.0
        self.daily_reset_time: Optional[datetime] = None

    def _normalize_symbol(self, symbol: str) -> str:
        return symbol.strip().upper()

    def _normalize_strategy(self, strategy: str) -> str:
        return strategy.strip().lower()

    def _roll_daily_window_if_needed(self, as_of: datetime):
        """Reset daily P&L automatically when date rolls over."""
        if self.daily_reset_time is None:
            self.daily_reset_time = as_of
            return

        if as_of.date() > self.daily_reset_time.date():
            self.daily_pnl = 0.0
            self.daily_reset_time = as_of
            print(f"🔄 Daily P&L auto-reset for new day at {self.daily_reset_time.isoformat()}")
        
    def can_open_position(
        self,
        risk_amount: float,
        symbol: Optional[str] = None,
        strategy: Optional[str] = None,
        as_of: Optional[datetime] = None,
    ) -> tuple[bool, str]:
        """Check if new position can be opened within risk limits."""

        evaluation_time = as_of or datetime.now()
        self._roll_daily_window_if_needed(evaluation_time)

        # Validate input before evaluating risk guardrails
        if not math.isfinite(risk_amount) or risk_amount <= 0:
            return False, f"Position risk must be a positive finite number, got: {risk_amount}"
        
        # Check daily kill-switch
        if self.daily_pnl <= self.config.daily_kill_switch:
            return False, f"Daily kill-switch triggered: P&L ${self.daily_pnl:.2f}"
        
        # Check max concurrent positions
        open_positions = [p for p in self.positions if p.status == PositionStatus.OPEN]
        if len(open_positions) >= self.config.max_concurrent_positions:
            return False, f"Max concurrent positions reached: {len(open_positions)}/{self.config.max_concurrent_positions}"
        
        # Check per-position risk floor/ceiling
        if risk_amount < self.config.min_risk_per_position:
            return False, f"Position risk ${risk_amount:.2f} is below minimum ${self.config.min_risk_per_position}"
        if risk_amount > self.config.max_risk_per_position:
            return False, f"Position risk ${risk_amount:.2f} exceeds max ${self.config.max_risk_per_position}"
        
        # Check aggregate risk limit
        current_aggregate_risk = sum(p.risk_amount for p in open_positions)
        if current_aggregate_risk + risk_amount > self.config.aggregate_open_risk:
            return False, f"Aggregate risk would exceed limit: ${current_aggregate_risk + risk_amount:.2f} > ${self.config.aggregate_open_risk}"

        # Optional concentration guardrail by symbol
        if symbol and symbol.strip():
            normalized_symbol = self._normalize_symbol(symbol)
            symbol_positions = [
                p for p in open_positions if self._normalize_symbol(p.symbol) == normalized_symbol
            ]
            symbol_risk = sum(p.risk_amount for p in symbol_positions)
            if symbol_risk + risk_amount > self.config.max_risk_per_symbol:
                return (
                    False,
                    f"{normalized_symbol} risk concentration would exceed limit: "
                    f"${symbol_risk + risk_amount:.2f} > ${self.config.max_risk_per_symbol}",
                )

            if len(symbol_positions) >= self.config.max_open_positions_per_symbol:
                return (
                    False,
                    f"{normalized_symbol} open-position cap reached: "
                    f"{len(symbol_positions)}/{self.config.max_open_positions_per_symbol}",
                )

        # Optional concentration guardrail by strategy
        if strategy and strategy.strip():
            normalized_strategy = self._normalize_strategy(strategy)
            strategy_positions = [
                p for p in open_positions if self._normalize_strategy(p.strategy) == normalized_strategy
            ]
            strategy_risk = sum(p.risk_amount for p in strategy_positions)
            if strategy_risk + risk_amount > self.config.max_risk_per_strategy:
                return (
                    False,
                    f"{normalized_strategy} strategy risk concentration would exceed limit: "
                    f"${strategy_risk + risk_amount:.2f} > ${self.config.max_risk_per_strategy}",
                )
            if len(strategy_positions) >= self.config.max_open_positions_per_strategy:
                return (
                    False,
                    f"{normalized_strategy} strategy cap reached: "
                    f"{len(strategy_positions)}/{self.config.max_open_positions_per_strategy}",
                )
        
        return True, "Position approved within risk limits"
    
    def add_position(self, position: Position) -> bool:
        """Add new position to tracking"""
        if any(p.position_id == position.position_id for p in self.positions):
            print(f"❌ Position rejected: duplicate position_id '{position.position_id}'")
            return False

        if position.status != PositionStatus.OPEN:
            print(
                f"❌ Position rejected: position '{position.position_id}' must start as OPEN, "
                f"got '{position.status.value}'"
            )
            return False

        if not position.symbol or not position.symbol.strip():
            print("❌ Position rejected: symbol must be non-empty")
            return False

        if not position.strategy or not position.strategy.strip():
            print("❌ Position rejected: strategy must be non-empty")
            return False

        if not math.isfinite(position.premium_collected) or position.premium_collected < 0:
            print(
                f"❌ Position rejected: premium_collected must be a finite non-negative number, "
                f"got {position.premium_collected}"
            )
            return False

        if position.risk_amount > 0:
            credit_to_risk_ratio = position.premium_collected / position.risk_amount
            if credit_to_risk_ratio < self.config.min_credit_to_risk_ratio:
                print(
                    "❌ Position rejected: credit/risk ratio "
                    f"{credit_to_risk_ratio:.3f} below minimum "
                    f"{self.config.min_credit_to_risk_ratio:.3f}"
                )
                return False

        normalized_symbol = self._normalize_symbol(position.symbol)
        normalized_strategy = self._normalize_strategy(position.strategy)

        can_open, reason = self.can_open_position(
            position.risk_amount,
            symbol=normalized_symbol,
            strategy=normalized_strategy,
        )
        if not can_open:
            print(f"❌ Position rejected: {reason}")
            return False
        
        position.symbol = normalized_symbol
        position.strategy = normalized_strategy

        self.positions.append(position)
        print(f"✅ Position opened: {position.symbol} ({position.strategy}) - Risk: ${position.risk_amount:.2f}")
        return True
    
    def close_position(self, position_id: str, pnl: float, as_of: Optional[datetime] = None) -> bool:
        """Close position and update P&L."""
        evaluation_time = as_of or datetime.now()
        self._roll_daily_window_if_needed(evaluation_time)

        if not math.isfinite(pnl):
            print(f"❌ Invalid close ignored for {position_id}: P&L must be finite, got {pnl}")
            return False

        for position in self.positions:
            if position.position_id == position_id and position.status == PositionStatus.OPEN:
                position.status = PositionStatus.CLOSED
                self.daily_pnl += pnl
                print(f"📊 Position closed: {position.symbol} - P&L: ${pnl:.2f} | Daily P&L: ${self.daily_pnl:.2f}")
                return True
        return False
    
    def get_status(self) -> Dict:
        """Get current risk status with capacity telemetry for dashboards/alerts."""
        open_positions = [p for p in self.positions if p.status == PositionStatus.OPEN]
        aggregate_risk = sum(p.risk_amount for p in open_positions)
        open_count = len(open_positions)
        kill_switch_active = self.daily_pnl <= self.config.daily_kill_switch
        symbol_risk: Dict[str, float] = {}
        symbol_position_counts: Dict[str, int] = {}
        strategy_position_counts: Dict[str, int] = {}
        strategy_risk: Dict[str, float] = {}
        for pos in open_positions:
            symbol = self._normalize_symbol(pos.symbol)
            strategy = self._normalize_strategy(pos.strategy)
            symbol_risk[symbol] = symbol_risk.get(symbol, 0.0) + pos.risk_amount
            symbol_position_counts[symbol] = symbol_position_counts.get(symbol, 0) + 1
            strategy_position_counts[strategy] = strategy_position_counts.get(strategy, 0) + 1
            strategy_risk[strategy] = strategy_risk.get(strategy, 0.0) + pos.risk_amount

        aggregate_risk_capacity = max(self.config.aggregate_open_risk, 0.0)
        drawdown_budget = abs(min(self.config.daily_kill_switch, 0.0))
        drawdown_used = abs(min(self.daily_pnl, 0.0))

        symbol_risk_utilization_pct = {
            symbol: round((risk / self.config.max_risk_per_symbol) * 100, 2)
            for symbol, risk in symbol_risk.items()
            if self.config.max_risk_per_symbol > 0
        }
        symbol_position_utilization_pct = {
            symbol: round((count / self.config.max_open_positions_per_symbol) * 100, 2)
            for symbol, count in symbol_position_counts.items()
            if self.config.max_open_positions_per_symbol > 0
        }
        strategy_position_utilization_pct = {
            strategy: round((count / self.config.max_open_positions_per_strategy) * 100, 2)
            for strategy, count in strategy_position_counts.items()
            if self.config.max_open_positions_per_strategy > 0
        }
        strategy_risk_utilization_pct = {
            strategy: round((risk / self.config.max_risk_per_strategy) * 100, 2)
            for strategy, risk in strategy_risk.items()
            if self.config.max_risk_per_strategy > 0
        }

        guardrail_alerts: List[str] = []
        aggregate_risk_utilization_pct = (
            round((aggregate_risk / aggregate_risk_capacity) * 100, 2)
            if aggregate_risk_capacity > 0
            else 0.0
        )
        daily_drawdown_utilization_pct = (
            round((drawdown_used / drawdown_budget) * 100, 2) if drawdown_budget > 0 else 0.0
        )

        if kill_switch_active:
            guardrail_alerts.append(
                f"KILL_SWITCH_ACTIVE: daily_pnl={self.daily_pnl:.2f} <= {self.config.daily_kill_switch:.2f}"
            )
        if aggregate_risk_utilization_pct >= 90:
            guardrail_alerts.append(
                f"AGGREGATE_RISK_HIGH: {aggregate_risk_utilization_pct:.2f}% of ${self.config.aggregate_open_risk:.2f}"
            )
        if daily_drawdown_utilization_pct >= 90:
            guardrail_alerts.append(
                f"DAILY_DRAWDOWN_HIGH: {daily_drawdown_utilization_pct:.2f}% of ${drawdown_budget:.2f} drawdown budget used"
            )

        position_slots_remaining = max(0, self.config.max_concurrent_positions - open_count)
        if position_slots_remaining <= 1:
            guardrail_alerts.append(
                f"POSITION_CAP_NEAR: {open_count}/{self.config.max_concurrent_positions} slots used"
            )

        for symbol, utilization in symbol_risk_utilization_pct.items():
            if utilization >= 90:
                guardrail_alerts.append(
                    f"SYMBOL_CONCENTRATION_HIGH: {symbol} at {utilization:.2f}% of symbol risk cap"
                )

        for symbol, utilization in symbol_position_utilization_pct.items():
            if utilization >= 90:
                guardrail_alerts.append(
                    f"SYMBOL_POSITION_CAP_HIGH: {symbol} at {utilization:.2f}% of symbol position cap"
                )

        for strategy, utilization in strategy_position_utilization_pct.items():
            if utilization >= 90:
                guardrail_alerts.append(
                    f"STRATEGY_CONCENTRATION_HIGH: {strategy} at {utilization:.2f}% "
                    f"of strategy position cap"
                )

        for strategy, utilization in strategy_risk_utilization_pct.items():
            if utilization >= 90:
                guardrail_alerts.append(
                    f"STRATEGY_RISK_HIGH: {strategy} at {utilization:.2f}% of strategy risk cap"
                )

        return {
            "daily_pnl": self.daily_pnl,
            "open_positions": open_count,
            "aggregate_risk": aggregate_risk,
            "kill_switch_active": kill_switch_active,
            "position_slots_remaining": position_slots_remaining,
            "aggregate_risk_remaining": max(0.0, self.config.aggregate_open_risk - aggregate_risk),
            "aggregate_risk_utilization_pct": aggregate_risk_utilization_pct,
            "daily_drawdown_remaining": max(0.0, self.daily_pnl - self.config.daily_kill_switch),
            "daily_drawdown_utilization_pct": daily_drawdown_utilization_pct,
            "max_risk_per_symbol": self.config.max_risk_per_symbol,
            "max_open_positions_per_symbol": self.config.max_open_positions_per_symbol,
            "max_open_positions_per_strategy": self.config.max_open_positions_per_strategy,
            "max_risk_per_strategy": self.config.max_risk_per_strategy,
            "symbol_risk": symbol_risk,
            "symbol_position_counts": symbol_position_counts,
            "symbol_risk_utilization_pct": symbol_risk_utilization_pct,
            "symbol_position_utilization_pct": symbol_position_utilization_pct,
            "strategy_position_counts": strategy_position_counts,
            "strategy_position_utilization_pct": strategy_position_utilization_pct,
            "strategy_risk": strategy_risk,
            "strategy_risk_utilization_pct": strategy_risk_utilization_pct,
            "guardrail_alerts": guardrail_alerts,
            "positions": [p.to_dict() for p in open_positions],
        }
    
    def reset_daily(self):
        """Reset daily P&L tracking"""
        self.daily_pnl = 0.0
        self.daily_reset_time = datetime.now()
        print(f"🔄 Daily P&L reset at {self.daily_reset_time.isoformat()}")
    
    def save_state(self, filepath: str = "trading/risk_state.json"):
        """Save risk manager state to file atomically using strict JSON."""
        # Validate persisted numerics before writing.
        daily_pnl = self._as_finite_float(self.daily_pnl, "daily_pnl")

        state = {
            "daily_pnl": daily_pnl,
            "daily_reset_time": self.daily_reset_time.isoformat() if self.daily_reset_time else None,
            "positions": [p.to_dict() for p in self.positions]
        }

        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        fd, tmp_path = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())

            os.replace(tmp_path, path)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def _as_finite_float(self, value: Any, field_name: str) -> float:
        """Convert persisted values to finite floats with clear errors."""
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"{field_name} must be finite, got {value}")
        return number

    def load_state(self, filepath: str = "trading/risk_state.json"):
        """Load risk manager state from file"""
        try:
            with open(filepath, 'r') as f:
                state = json.load(f)

            raw_daily_pnl = state.get("daily_pnl", 0.0)
            self.daily_pnl = self._as_finite_float(raw_daily_pnl, "daily_pnl")

            if state.get("daily_reset_time"):
                self.daily_reset_time = datetime.fromisoformat(state["daily_reset_time"])
            else:
                self.daily_reset_time = None

            # Reset in-memory positions before restore to avoid duplicate entries
            # when load_state is called multiple times in a process.
            self.positions = []

            # Restore positions; skip malformed entries instead of dropping full state.
            seen_position_ids: set[str] = set()
            for idx, p_dict in enumerate(state.get("positions", [])):
                try:
                    risk_amount = self._as_finite_float(p_dict["risk_amount"], "risk_amount")
                    premium_collected = self._as_finite_float(
                        p_dict["premium_collected"], "premium_collected"
                    )
                    if risk_amount <= 0:
                        raise ValueError(f"risk_amount must be > 0, got {risk_amount}")
                    if premium_collected < 0:
                        raise ValueError(
                            f"premium_collected must be >= 0, got {premium_collected}"
                        )

                    position_id = str(p_dict["position_id"]).strip()
                    if not position_id:
                        raise ValueError("position_id must be non-empty")
                    if position_id in seen_position_ids:
                        raise ValueError(f"duplicate position_id in state: {position_id}")

                    position = Position(
                        symbol=self._normalize_symbol(str(p_dict["symbol"])),
                        strategy=self._normalize_strategy(str(p_dict["strategy"])),
                        entry_time=datetime.fromisoformat(p_dict["entry_time"]),
                        risk_amount=risk_amount,
                        premium_collected=premium_collected,
                        status=PositionStatus(p_dict["status"]),
                        position_id=position_id,
                    )
                    self.positions.append(position)
                    seen_position_ids.add(position_id)
                except (ValueError, KeyError, TypeError) as position_error:
                    print(
                        f"⚠️ Skipping malformed position at index {idx} from {filepath}: "
                        f"{position_error}"
                    )
        except FileNotFoundError:
            print("No saved state found, starting fresh")
        except (JSONDecodeError, ValueError, KeyError, TypeError) as e:
            # Corrupt/incompatible state should not crash the bot.
            print(f"⚠️ Failed to load risk state from {filepath}: {e}. Starting fresh.")
            self.daily_pnl = 0.0
            self.daily_reset_time = None
            self.positions = []
