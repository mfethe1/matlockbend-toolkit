"""
Risk Management Framework
Position sizing, aggregate risk tracking, kill-switch monitoring
"""

from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class RiskManager:
    """
    Enforce trading guardrails and risk limits
    
    Configured limits:
    - Max risk per position: $500-$5,000
    - Aggregate open risk: $15,000 max
    - Daily kill-switch: -$2,000
    - Max 5 concurrent positions
    """
    
    def __init__(
        self,
        max_position_risk_min: float = 500.0,
        max_position_risk_max: float = 5000.0,
        max_aggregate_risk: float = 15000.0,
        daily_loss_limit: float = -2000.0,
        max_positions: int = 5
    ):
        """Initialize with Michael's approved guardrails"""
        self.max_position_risk_min = max_position_risk_min
        self.max_position_risk_max = max_position_risk_max
        self.max_aggregate_risk = max_aggregate_risk
        self.daily_loss_limit = daily_loss_limit
        self.max_positions = max_positions
        
        # State tracking
        self.positions: Dict[str, Dict] = {}
        self.daily_pnl = 0.0
        self.last_reset = datetime.now().date()
        self.kill_switch_triggered = False
        
        logger.info(f"RiskManager initialized with guardrails: "
                   f"pos_risk=${max_position_risk_min}-${max_position_risk_max}, "
                   f"agg_risk=${max_aggregate_risk}, "
                   f"kill_switch=${daily_loss_limit}, "
                   f"max_pos={max_positions}")
    
    def reset_daily_tracking(self):
        """Reset daily P&L at market open"""
        today = datetime.now().date()
        if today > self.last_reset:
            logger.info(f"Resetting daily P&L from ${self.daily_pnl:.2f}")
            self.daily_pnl = 0.0
            self.kill_switch_triggered = False
            self.last_reset = today
    
    def calculate_position_risk(
        self,
        ticker: str,
        quantity: int,
        entry_price: float,
        stop_loss: Optional[float] = None
    ) -> float:
        """
        Calculate max potential loss for a position
        
        Args:
            ticker: Stock/option symbol
            quantity: Position size
            entry_price: Entry price per contract/share
            stop_loss: Optional stop-loss price (default: -20% of entry)
            
        Returns:
            Max risk in dollars
        """
        if stop_loss is None:
            # Default 20% stop loss if not specified
            stop_loss = entry_price * 0.80
        
        risk_per_unit = abs(entry_price - stop_loss)
        total_risk = risk_per_unit * abs(quantity)
        
        return total_risk
    
    def validate_new_position(
        self,
        ticker: str,
        quantity: int,
        entry_price: float,
        stop_loss: Optional[float] = None
    ) -> tuple[bool, str]:
        """
        Validate new position against all guardrails
        
        Returns:
            (is_valid, reason)
        """
        self.reset_daily_tracking()
        
        # Check kill switch
        if self.kill_switch_triggered:
            return False, f"Kill switch triggered (daily P&L: ${self.daily_pnl:.2f})"
        
        # Check max positions
        if len(self.positions) >= self.max_positions:
            return False, f"Max positions reached ({self.max_positions})"
        
        # Check position risk
        position_risk = self.calculate_position_risk(ticker, quantity, entry_price, stop_loss)
        
        if position_risk < self.max_position_risk_min:
            return False, f"Position risk ${position_risk:.2f} below minimum ${self.max_position_risk_min}"
        
        if position_risk > self.max_position_risk_max:
            return False, f"Position risk ${position_risk:.2f} exceeds maximum ${self.max_position_risk_max}"
        
        # Check aggregate risk
        current_aggregate = sum(p['risk'] for p in self.positions.values())
        new_aggregate = current_aggregate + position_risk
        
        if new_aggregate > self.max_aggregate_risk:
            return False, (f"New aggregate risk ${new_aggregate:.2f} exceeds "
                          f"maximum ${self.max_aggregate_risk}")
        
        logger.info(f"Position validated: {ticker} qty={quantity} risk=${position_risk:.2f}")
        return True, "Position approved"
    
    def add_position(
        self,
        ticker: str,
        quantity: int,
        entry_price: float,
        stop_loss: Optional[float] = None,
        position_type: str = "option"
    ) -> bool:
        """
        Add a new position to tracking
        
        Returns:
            True if added successfully
        """
        is_valid, reason = self.validate_new_position(ticker, quantity, entry_price, stop_loss)
        
        if not is_valid:
            logger.warning(f"Position rejected: {reason}")
            return False
        
        position_risk = self.calculate_position_risk(ticker, quantity, entry_price, stop_loss)
        
        self.positions[ticker] = {
            'ticker': ticker,
            'quantity': quantity,
            'entry_price': entry_price,
            'stop_loss': stop_loss or entry_price * 0.80,
            'risk': position_risk,
            'type': position_type,
            'opened_at': datetime.now(),
            'current_price': entry_price,
            'unrealized_pnl': 0.0
        }
        
        logger.info(f"Position added: {ticker} (risk=${position_risk:.2f})")
        return True
    
    def update_position_price(self, ticker: str, current_price: float):
        """Update current price and unrealized P&L for position"""
        if ticker not in self.positions:
            return
        
        pos = self.positions[ticker]
        pos['current_price'] = current_price
        
        # Calculate unrealized P&L
        pnl = (current_price - pos['entry_price']) * pos['quantity']
        pos['unrealized_pnl'] = pnl
        
        logger.debug(f"{ticker} updated: price=${current_price:.2f}, uPnL=${pnl:.2f}")
    
    def close_position(self, ticker: str, exit_price: float) -> float:
        """
        Close position and realize P&L
        
        Returns:
            Realized P&L
        """
        if ticker not in self.positions:
            logger.warning(f"Cannot close {ticker}: position not found")
            return 0.0
        
        pos = self.positions[ticker]
        realized_pnl = (exit_price - pos['entry_price']) * pos['quantity']
        
        self.daily_pnl += realized_pnl
        
        logger.info(f"Position closed: {ticker} realized P&L=${realized_pnl:.2f}, "
                   f"daily P&L=${self.daily_pnl:.2f}")
        
        del self.positions[ticker]
        
        # Check kill switch
        if self.daily_pnl <= self.daily_loss_limit:
            self.trigger_kill_switch()
        
        return realized_pnl
    
    def trigger_kill_switch(self):
        """Trigger emergency kill switch - close all positions"""
        logger.critical(f"🚨 KILL SWITCH TRIGGERED: Daily P&L ${self.daily_pnl:.2f} "
                       f"hit limit ${self.daily_loss_limit}")
        
        self.kill_switch_triggered = True
        
        # In production, this would force-close all positions
        # For now, just flag and prevent new positions
        return {
            'triggered': True,
            'daily_pnl': self.daily_pnl,
            'limit': self.daily_loss_limit,
            'positions_to_close': list(self.positions.keys())
        }
    
    def get_status(self) -> Dict:
        """Get current risk status"""
        self.reset_daily_tracking()
        
        aggregate_risk = sum(p['risk'] for p in self.positions.values())
        unrealized_pnl = sum(p['unrealized_pnl'] for p in self.positions.values())
        
        return {
            'kill_switch_active': self.kill_switch_triggered,
            'daily_pnl': self.daily_pnl,
            'unrealized_pnl': unrealized_pnl,
            'daily_loss_limit': self.daily_loss_limit,
            'remaining_loss_buffer': self.daily_loss_limit - self.daily_pnl,
            'positions_count': len(self.positions),
            'max_positions': self.max_positions,
            'aggregate_risk': aggregate_risk,
            'max_aggregate_risk': self.max_aggregate_risk,
            'remaining_risk_capacity': self.max_aggregate_risk - aggregate_risk,
            'positions': list(self.positions.values())
        }


if __name__ == '__main__':
    # Test risk manager with approved guardrails
    rm = RiskManager()
    
    # Test position validation
    is_valid, reason = rm.validate_new_position('AAPL', 10, 150.0)
    print(f"Position validation: {is_valid} - {reason}")
    
    # Test adding position
    rm.add_position('AAPL', 10, 150.0)
    
    # Check status
    status = rm.get_status()
    print(f"Risk status: {status}")
