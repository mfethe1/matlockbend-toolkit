"""
Trading Bot Main Orchestrator
Coordinates UnusualWhales flow analysis, Massive.com data, and risk management
"""

import math
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

try:
    # Package-style imports (e.g., `python -m trading.main`, test runners)
    from .config import config
    from .risk_manager import RiskManager, Position, PositionStatus
    from .unusual_whales import UnusualWhalesClient
    from .massive_client import MassiveClient
    from .orats_client import ORATSClient
except ImportError:  # pragma: no cover - fallback for direct script execution
    from config import config
    from risk_manager import RiskManager, Position, PositionStatus
    from unusual_whales import UnusualWhalesClient
    from massive_client import MassiveClient
    from orats_client import ORATSClient

class TradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self):
        self.config = config
        self.state_file = str(Path(__file__).resolve().parent / "risk_state.json")
        self.risk_manager = RiskManager(config)
        self.risk_manager.load_state(self.state_file)
        self.whales_client = UnusualWhalesClient(config.unusual_whales_api_key)
        self.massive_client = MassiveClient(config.massive_api_key)
        self.orats_client = ORATSClient(config.orats_api_key)
        
        print("🤖 Trading Bot initialized")
        print(f"📊 Risk limits: ${config.max_risk_per_position}/position, ${config.aggregate_open_risk} aggregate, ${config.daily_kill_switch} daily kill-switch")
        print(f"🎯 Max {config.max_concurrent_positions} concurrent positions")
        print()
    
    def _dedupe_high_iv_stocks(self, high_iv_stocks: List[Dict]) -> List[Dict]:
        """Deduplicate upstream ticker rows, keeping the highest IV-rank row per symbol."""
        best_by_ticker: Dict[str, Dict] = {}
        for stock in high_iv_stocks:
            ticker = str(stock.get("ticker", "")).upper().strip()
            if not ticker:
                continue

            current_best = best_by_ticker.get(ticker)
            candidate_iv_rank = self._to_float(stock.get("iv_rank"), default=float("-inf"))
            current_iv_rank = self._to_float(
                current_best.get("iv_rank") if current_best else None,
                default=float("-inf"),
            )

            if current_best is None or candidate_iv_rank > current_iv_rank:
                canonical_stock = dict(stock)
                canonical_stock["ticker"] = ticker
                canonical_stock["iv_rank"] = candidate_iv_rank
                best_by_ticker[ticker] = canonical_stock

        return list(best_by_ticker.values())

    def _to_float(self, value, default: float = 0.0) -> float:
        """Best-effort float coercion for API payload normalization."""
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return default

        if not math.isfinite(parsed):
            return default

        return parsed

    def _extract_last_price(self, stock: Dict) -> tuple[Optional[float], str]:
        """Normalize last price payload and reject malformed rows before proposal logic."""
        raw_last_price = stock.get("last_price")
        if raw_last_price is None:
            return None, "Missing last_price"

        try:
            last_price = float(raw_last_price)
        except (TypeError, ValueError):
            return None, f"Invalid last_price value: {raw_last_price!r}"

        if not math.isfinite(last_price):
            return None, f"Non-finite last_price value: {last_price}"

        if last_price <= 0:
            return None, f"Non-positive last_price value: {last_price}"

        return last_price, "Last price valid"

    def _passes_liquidity_checks(self, stock: Dict) -> tuple[bool, str]:
        """Apply lightweight liquidity checks to avoid thin underlyings."""
        raw_volume = stock.get("volume")
        if raw_volume is None:
            # Allow legacy data rows that don't include volume metadata.
            return True, "No volume provided"

        try:
            volume = float(raw_volume)
        except (TypeError, ValueError):
            return False, f"Invalid underlying volume value: {raw_volume!r}"

        if volume < self.config.min_option_volume:
            return (
                False,
                f"Underlying volume {volume:.0f} below minimum {self.config.min_option_volume}",
            )

        return True, "Liquidity checks passed"

    def _parse_earnings_date(self, stock: Dict) -> Optional[datetime]:
        """Best-effort parsing for earnings date fields from upstream payloads."""
        raw_earnings_date = stock.get("earnings_date")
        if raw_earnings_date in (None, ""):
            return None

        if isinstance(raw_earnings_date, datetime):
            return raw_earnings_date

        if isinstance(raw_earnings_date, date):
            return datetime.combine(raw_earnings_date, datetime.min.time())

        if isinstance(raw_earnings_date, (int, float)):
            try:
                numeric = float(raw_earnings_date)
            except (TypeError, ValueError):
                return None

            if not math.isfinite(numeric):
                return None

            # Many market-data payloads emit Unix milliseconds.
            # Treat very large values as ms and normalize to seconds.
            timestamp_seconds = numeric / 1000 if abs(numeric) >= 1_000_000_000_000 else numeric
            try:
                return datetime.fromtimestamp(timestamp_seconds)
            except (OverflowError, OSError, ValueError):
                return None

        if not isinstance(raw_earnings_date, str):
            return None

        normalized = raw_earnings_date.strip()
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"

        # Try date-only then full ISO8601.
        for parser in (
            lambda value: datetime.strptime(value, "%Y-%m-%d"),
            datetime.fromisoformat,
        ):
            try:
                parsed = parser(normalized)
                if parsed.tzinfo is not None:
                    parsed = parsed.replace(tzinfo=None)
                return parsed
            except ValueError:
                continue

        return None

    def _passes_earnings_window_check(self, stock: Dict) -> tuple[bool, str]:
        """Avoid opening premium-selling trades too close to earnings events."""
        earnings_dt = self._parse_earnings_date(stock)
        if earnings_dt is None:
            if stock.get("earnings_date") in (None, ""):
                return True, "No earnings date provided"
            return False, f"Invalid earnings_date payload: {stock.get('earnings_date')!r}"

        days_until_earnings = (earnings_dt.date() - datetime.now().date()).days
        if days_until_earnings <= self.config.min_days_before_earnings:
            return (
                False,
                f"Earnings in {days_until_earnings} days; required buffer is > {self.config.min_days_before_earnings} days",
            )

        return True, "Earnings window checks passed"

    def _extract_bid_ask(self, quote: Dict) -> tuple[Optional[float], Optional[float]]:
        """Normalize bid/ask fields from snapshot quote payloads."""
        bid = quote.get("bid")
        ask = quote.get("ask")

        # Massive snapshots can use multiple naming conventions.
        if bid is None:
            bid = quote.get("bp")
        if ask is None:
            ask = quote.get("ap")
        if bid is None:
            bid = quote.get("b")
        if ask is None:
            ask = quote.get("a")

        # Do NOT treat generic price keys (e.g., p/P) as bid/ask.
        # Those can be last-trade fields and would distort spread checks.

        try:
            bid_value = float(bid) if bid is not None else None
            ask_value = float(ask) if ask is not None else None
        except (TypeError, ValueError):
            return None, None

        if bid_value is not None and not math.isfinite(bid_value):
            return None, None
        if ask_value is not None and not math.isfinite(ask_value):
            return None, None

        return bid_value, ask_value

    def _option_spread_width_ratio(self, quote: Dict) -> Optional[float]:
        """Return normalized spread width ((ask-bid)/mid) for an option quote."""
        bid, ask = self._extract_bid_ask(quote)
        if bid is None or ask is None:
            return None
        if ask <= bid:
            return None

        mid = (bid + ask) / 2
        if mid <= 0:
            return None

        return (ask - bid) / mid

    def _passes_option_spread_check(self, ticker: str, strategy: str) -> tuple[bool, str]:
        """Reject proposals when representative option contracts have wide bid/ask spreads."""
        option_types_by_strategy = {
            "bull_put_spread": ["put"],
            "bear_call_spread": ["call"],
            "iron_condor": ["call", "put"],
        }
        option_types = option_types_by_strategy.get(strategy, [])
        if not option_types:
            return True, "No spread check for strategy"

        expiration_floor = (datetime.now() + timedelta(days=21)).strftime("%Y-%m-%d")

        for option_type in option_types:
            selection = self.massive_client.get_delta_for_strike_selection(
                ticker=ticker,
                target_delta=0.30,
                option_type=option_type,
                expiration_gte=expiration_floor,
            )
            if not selection:
                return False, f"No liquid {option_type} contract found near 0.30 delta"

            spread_ratio = self._option_spread_width_ratio(selection.get("greeks", {}).get("last_quote", {}))
            if spread_ratio is None:
                return False, f"Missing/invalid {option_type} bid-ask quote"

            if spread_ratio > self.config.max_spread_width:
                return (
                    False,
                    f"{option_type.title()} spread too wide ({spread_ratio:.2%} > {self.config.max_spread_width:.2%})",
                )

        return True, "Option spread checks passed"

    def scan_for_opportunities(self) -> List[Dict]:
        """
        Scan for trading opportunities using UnusualWhales flow + Massive.com data
        Returns list of potential trades with confidence scores
        """
        print("🔍 Scanning for opportunities...", flush=True)
        opportunities = []
        
        # Step 1: Get high IV stocks from Massive.com
        high_iv_stocks = self.massive_client.find_high_iv_stocks(min_iv_rank=self.config.min_iv_rank)
        deduped_stocks = self._dedupe_high_iv_stocks(high_iv_stocks)
        print(f"📈 Found {len(high_iv_stocks)} high IV stocks ({len(deduped_stocks)} unique tickers)", flush=True)
        
        # Step 2: Analyze unusual options flow for each unique ticker
        for stock in deduped_stocks:
            ticker = stock['ticker']

            liquid, reason = self._passes_liquidity_checks(stock)
            if not liquid:
                print(f"  ⚠️ Skipping {ticker}: {reason}", flush=True)
                continue

            earnings_ok, earnings_reason = self._passes_earnings_window_check(stock)
            if not earnings_ok:
                print(f"  ⚠️ Skipping {ticker}: {earnings_reason}", flush=True)
                continue
            
            last_price, price_reason = self._extract_last_price(stock)
            if last_price is None:
                print(f"  ⚠️ Skipping {ticker}: {price_reason}", flush=True)
                continue

            # Get flow sentiment from UnusualWhales
            sentiment = self.whales_client.analyze_flow_sentiment(ticker)
            
            # Get confirmation score
            confirmation_score = self.whales_client.get_confirmation_score(ticker)
            
            # Only consider opportunities with decent confirmation
            if confirmation_score >= self.config.min_confirmation_score:
                opportunity = {
                    'ticker': ticker,
                    'iv_rank': stock['iv_rank'],
                    'sentiment': sentiment,
                    'confirmation_score': confirmation_score,
                    'last_price': last_price,
                    'timestamp': datetime.now().isoformat()
                }

                # Enrich with ORATS analytics (IV rank, term structure, skew, earnings)
                orats_score = self.orats_client.score_ticker_for_selling(ticker)
                if orats_score:
                    opportunity['orats'] = orats_score
                    opportunity['orats_score'] = orats_score['score']
                    opportunity['iv_hv_spread'] = orats_score['iv_hv_spread']
                    opportunity['days_to_earnings'] = orats_score['days_to_earnings']
                    # Skip if ORATS says too close to earnings
                    if orats_score['days_to_earnings'] < self.config.min_days_before_earnings and orats_score['days_to_earnings'] > 0:
                        print(f"  ⚠️ Skipping {ticker}: ORATS shows {orats_score['days_to_earnings']}d to earnings", flush=True)
                        continue
                else:
                    opportunity['orats'] = None
                    opportunity['orats_score'] = 0

                opportunities.append(opportunity)
                
                orats_tag = f" ORATS:{orats_score['score']:.0f}/100" if orats_score else ""
                print(f"  ✅ {ticker}: {sentiment['sentiment']} (UW:{confirmation_score:.1f}/100{orats_tag})", flush=True)
        
        # Sort by combined score: 60% UW confirmation + 40% ORATS score
        opportunities.sort(
            key=lambda x: x['confirmation_score'] * 0.6 + x.get('orats_score', 0) * 0.4,
            reverse=True,
        )
        
        print(f"🎯 Found {len(opportunities)} high-confidence opportunities", flush=True)
        return opportunities
    
    def select_strategy(self, opportunity: Dict) -> Optional[str]:
        """
        Select appropriate strategy based on sentiment and market conditions
        Returns: strategy name or None if no suitable strategy
        """
        sentiment = opportunity['sentiment']['sentiment']
        
        if sentiment == 'NEUTRAL':
            # High IV + neutral sentiment = iron condor or short straddle
            return 'iron_condor'
        elif sentiment == 'BULLISH':
            # Bullish flow = bull put spread or sell cash-secured puts
            return 'bull_put_spread'
        elif sentiment == 'BEARISH':
            # Bearish flow = bear call spread
            return 'bear_call_spread'
        
        return None
    
    def _extract_stock_price_from_quote(self, quote: Dict) -> Optional[float]:
        """Best-effort stock price extraction across snapshot payload variants."""
        candidate_paths = [
            ("day", "c"),
            ("min", "c"),
            ("lastTrade", "p"),
            ("prevDay", "c"),
        ]

        for section, key in candidate_paths:
            section_data = quote.get(section)
            if not isinstance(section_data, dict):
                continue

            raw_price = section_data.get(key)
            try:
                price = float(raw_price)
            except (TypeError, ValueError):
                continue

            if price > 0:
                return price

        return None

    def _contract_liquidity_cap(self, stock_price: float) -> int:
        """Scale max contracts down for higher-priced underlyings to reduce fill risk."""
        if stock_price >= 500:
            return 5
        if stock_price >= 250:
            return 7
        return 10

    def _available_risk_budget(self, ticker: str, strategy: str) -> float:
        """Estimate remaining risk budget for one new position after concentration caps."""
        status = self.risk_manager.get_status()
        aggregate_remaining = float(status.get("aggregate_risk_remaining", 0.0))

        symbol = ticker.upper().strip()
        symbol_used = float(status.get("symbol_risk", {}).get(symbol, 0.0))
        symbol_remaining = self.config.max_risk_per_symbol - symbol_used

        normalized_strategy = strategy.lower().strip()
        strategy_used = float(status.get("strategy_risk", {}).get(normalized_strategy, 0.0))
        strategy_remaining = self.config.max_risk_per_strategy - strategy_used

        return max(0.0, min(self.config.max_risk_per_position, aggregate_remaining, symbol_remaining, strategy_remaining))

    def calculate_position_sizing(self, strategy: str, ticker: str) -> Dict:
        """
        Calculate position size based on risk tolerance and strategy
        Returns: {
            'contracts': int,
            'risk_amount': float,
            'expected_premium': float
        }
        """
        quote = self.massive_client.get_stock_quote(ticker)
        if not quote:
            return {'contracts': 0, 'risk_amount': 0, 'expected_premium': 0}

        stock_price = self._extract_stock_price_from_quote(quote)
        if stock_price is None:
            return {'contracts': 0, 'risk_amount': 0, 'expected_premium': 0}

        liquidity_cap = self._contract_liquidity_cap(stock_price)
        available_risk_budget = self._available_risk_budget(ticker=ticker, strategy=strategy)

        if available_risk_budget < self.config.min_risk_per_position:
            return {'contracts': 0, 'risk_amount': 0, 'expected_premium': 0}

        # Position sizing based on strategy
        if strategy == 'iron_condor':
            # Risk = width of wings * contracts * 100
            # Typically $5 wide wings
            wing_width = 5.0
            max_contracts = int(available_risk_budget / (wing_width * 100))
            contracts = min(max_contracts, liquidity_cap)
            risk_amount = wing_width * contracts * 100
            expected_premium = wing_width * 0.30 * contracts * 100  # ~30% of width as credit

        elif strategy in ['bull_put_spread', 'bear_call_spread']:
            # Credit spread: $5 wide
            spread_width = 5.0
            max_contracts = int(available_risk_budget / (spread_width * 100))
            contracts = min(max_contracts, liquidity_cap)
            risk_amount = spread_width * contracts * 100
            expected_premium = spread_width * 0.35 * contracts * 100  # ~35% of width as credit

        else:
            contracts = 0
            risk_amount = 0
            expected_premium = 0

        return {
            'contracts': contracts,
            'risk_amount': risk_amount,
            'expected_premium': expected_premium
        }
    
    def _projected_guardrail_snapshot(self, ticker: str, strategy: str, risk_amount: float) -> Dict:
        """Estimate post-trade capacity so approvers can see portfolio impact instantly."""
        status = self.risk_manager.get_status()

        aggregate_risk = float(status.get("aggregate_risk", 0.0))
        open_positions = int(status.get("open_positions", 0))

        symbol = ticker.upper().strip()
        symbol_risk = float(status.get("symbol_risk", {}).get(symbol, 0.0))

        normalized_strategy = strategy.lower().strip()
        strategy_risk = float(status.get("strategy_risk", {}).get(normalized_strategy, 0.0))

        projected_aggregate = aggregate_risk + risk_amount
        projected_symbol_risk = symbol_risk + risk_amount
        projected_strategy_risk = strategy_risk + risk_amount

        aggregate_limit = float(self.config.aggregate_open_risk)
        symbol_limit = float(self.config.max_risk_per_symbol)
        strategy_limit = float(self.config.max_risk_per_strategy)

        return {
            "projected_open_positions": open_positions + 1,
            "projected_aggregate_risk": projected_aggregate,
            "projected_aggregate_risk_utilization_pct": round((projected_aggregate / aggregate_limit) * 100, 2)
            if aggregate_limit > 0
            else 0.0,
            "projected_symbol_risk": projected_symbol_risk,
            "projected_symbol_risk_utilization_pct": round((projected_symbol_risk / symbol_limit) * 100, 2)
            if symbol_limit > 0
            else 0.0,
            "projected_strategy_risk": projected_strategy_risk,
            "projected_strategy_risk_utilization_pct": round((projected_strategy_risk / strategy_limit) * 100, 2)
            if strategy_limit > 0
            else 0.0,
        }

    def propose_trade(self, opportunity: Dict) -> Optional[Dict]:
        """
        Propose a trade for agent approval
        Returns: trade proposal or None if not suitable
        """
        strategy = self.select_strategy(opportunity)
        if not strategy:
            return None
        
        ticker = opportunity['ticker']
        sizing = self.calculate_position_sizing(strategy, ticker)
        
        if sizing['contracts'] == 0:
            return None

        premium_to_risk_ratio = (
            sizing['expected_premium'] / sizing['risk_amount']
            if sizing['risk_amount'] > 0
            else 0.0
        )
        if premium_to_risk_ratio < self.config.min_credit_to_risk_ratio:
            print(
                "  ❌ Trade rejected by premium/risk filter: "
                f"{premium_to_risk_ratio:.2f} < {self.config.min_credit_to_risk_ratio:.2f}"
            )
            return None

        spread_ok, spread_reason = self._passes_option_spread_check(ticker, strategy)
        if not spread_ok:
            print(f"  ❌ Trade rejected by options-spread filter: {spread_reason}")
            return None
        
        # Check if risk manager allows this position
        can_open, reason = self.risk_manager.can_open_position(
            sizing['risk_amount'],
            symbol=ticker,
            strategy=strategy,
        )
        if not can_open:
            print(f"  ❌ Trade rejected by risk manager: {reason}")
            return None
        
        proposal = {
            'ticker': ticker,
            'strategy': strategy,
            'contracts': sizing['contracts'],
            'risk_amount': sizing['risk_amount'],
            'expected_premium': sizing['expected_premium'],
            'premium_to_risk_ratio': premium_to_risk_ratio,
            'sentiment': opportunity['sentiment']['sentiment'],
            'confirmation_score': opportunity['confirmation_score'],
            'reason': f"{opportunity['sentiment']['sentiment']} flow confirmed by {opportunity['confirmation_score']:.0f}/100 whale activity",
            'timestamp': datetime.now().isoformat(),
            'projected_risk': self._projected_guardrail_snapshot(
                ticker=ticker,
                strategy=strategy,
                risk_amount=sizing['risk_amount'],
            ),
        }
        
        return proposal
    
    def log_decision(self, decision_type: str, details: Dict):
        """Log all trading decisions for agent oversight"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'decision_type': decision_type,
            'details': details
        }
        
        # In production, this would write to a structured log file
        # For now, print to console
        print(f"\n📝 DECISION LOG [{decision_type}]:")
        for key, value in details.items():
            print(f"  {key}: {value}")
        print()
    
    def _proposal_fits_portfolio(
        self,
        proposal: Dict,
        current_open_positions: int,
        current_aggregate_risk: float,
        staged_proposals: List[Dict],
    ) -> tuple[bool, str]:
        """Check whether this proposal still fits portfolio limits when combined with other staged proposals."""
        projected_positions = current_open_positions + len(staged_proposals) + 1
        if projected_positions > self.config.max_concurrent_positions:
            return (
                False,
                f"Would exceed max concurrent positions when staged: {projected_positions}/{self.config.max_concurrent_positions}",
            )

        staged_risk = sum(p["risk_amount"] for p in staged_proposals)
        projected_aggregate = current_aggregate_risk + staged_risk + proposal["risk_amount"]
        if projected_aggregate > self.config.aggregate_open_risk:
            return (
                False,
                f"Would exceed aggregate risk when staged: ${projected_aggregate:.2f}/${self.config.aggregate_open_risk}",
            )

        symbol = proposal["ticker"].upper()
        open_symbol_positions = [
            p
            for p in self.risk_manager.positions
            if p.status == PositionStatus.OPEN and p.symbol.upper() == symbol
        ]
        staged_symbol_positions = [
            p for p in staged_proposals if p["ticker"].upper() == symbol
        ]

        projected_symbol_count = len(open_symbol_positions) + len(staged_symbol_positions) + 1
        if projected_symbol_count > self.config.max_open_positions_per_symbol:
            return (
                False,
                f"Would exceed {symbol} open-position cap when staged: "
                f"{projected_symbol_count}/{self.config.max_open_positions_per_symbol}",
            )

        open_symbol_risk = sum(p.risk_amount for p in open_symbol_positions)
        staged_symbol_risk = sum(p["risk_amount"] for p in staged_symbol_positions)
        projected_symbol_risk = open_symbol_risk + staged_symbol_risk + proposal["risk_amount"]
        if projected_symbol_risk > self.config.max_risk_per_symbol:
            return (
                False,
                f"Would exceed {symbol} symbol risk when staged: ${projected_symbol_risk:.2f}/${self.config.max_risk_per_symbol}",
            )

        strategy = proposal["strategy"].lower()
        open_strategy_positions = [
            p
            for p in self.risk_manager.positions
            if p.status == PositionStatus.OPEN and p.strategy.lower() == strategy
        ]
        staged_strategy_positions = [
            p for p in staged_proposals if p["strategy"].lower() == strategy
        ]
        projected_strategy_count = (
            len(open_strategy_positions) + len(staged_strategy_positions) + 1
        )
        if projected_strategy_count > self.config.max_open_positions_per_strategy:
            return (
                False,
                f"Would exceed {strategy} strategy cap when staged: "
                f"{projected_strategy_count}/{self.config.max_open_positions_per_strategy}",
            )

        open_strategy_risk = sum(p.risk_amount for p in open_strategy_positions)
        staged_strategy_risk = sum(
            p["risk_amount"]
            for p in staged_proposals
            if p["strategy"].lower() == strategy
        )
        projected_strategy_risk = (
            open_strategy_risk + staged_strategy_risk + proposal["risk_amount"]
        )
        if projected_strategy_risk > self.config.max_risk_per_strategy:
            return (
                False,
                f"Would exceed {strategy} strategy risk when staged: "
                f"${projected_strategy_risk:.2f}/${self.config.max_risk_per_strategy}",
            )

        return True, "Fits staged portfolio limits"

    def run_scan_cycle(self):
        """Run one complete scan and trading cycle"""
        print(f"\n{'='*60}", flush=True)
        print(f"🕒 Trading Scan Cycle - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
        print(f"{'='*60}\n", flush=True)
        
        # Step 1: Scan for opportunities
        opportunities = self.scan_for_opportunities()
        
        if not opportunities:
            print("ℹ️  No high-confidence opportunities found", flush=True)
            return

        open_positions = [p for p in self.risk_manager.positions if p.status == PositionStatus.OPEN]
        current_open_positions = len(open_positions)
        current_aggregate_risk = sum(p.risk_amount for p in open_positions)
        
        # Step 2: Generate trade proposals that are executable as a set
        proposals = []
        for opp in opportunities[:5]:  # Top 5 opportunities
            proposal = self.propose_trade(opp)
            if not proposal:
                continue

            fits, reason = self._proposal_fits_portfolio(
                proposal,
                current_open_positions=current_open_positions,
                current_aggregate_risk=current_aggregate_risk,
                staged_proposals=proposals,
            )
            if not fits:
                print(f"  ⚠️ Proposal skipped: {proposal['ticker']} - {reason}")
                continue

            proposals.append(proposal)
        
        if not proposals:
            print("ℹ️  No suitable trade proposals generated")
            return
        
        # Step 3: Present proposals for agent approval
        print(f"\n📋 Generated {len(proposals)} trade proposals:\n", flush=True)
        for i, proposal in enumerate(proposals, 1):
            print(f"  {i}. {proposal['ticker']} - {proposal['strategy']}", flush=True)
            print(f"     Contracts: {proposal['contracts']} | Risk: ${proposal['risk_amount']:.2f} | Premium: ${proposal['expected_premium']:.2f}", flush=True)
            print(f"     Sentiment: {proposal['sentiment']} | Confidence: {proposal['confirmation_score']:.0f}/100", flush=True)
            print(f"     Reason: {proposal['reason']}", flush=True)
            print()
        
        # Step 4: Log for agent oversight
        self.log_decision("TRADE_PROPOSALS_GENERATED", {
            'num_opportunities': len(opportunities),
            'num_proposals': len(proposals),
            'proposals': proposals
        })
        
        # Step 5: Risk status
        risk_status = self.risk_manager.get_status()
        print(f"💰 Current Risk Status:")
        print(f"  Daily P&L: ${risk_status['daily_pnl']:.2f}")
        print(f"  Open Positions: {risk_status['open_positions']}/{self.config.max_concurrent_positions}")
        print(f"  Aggregate Risk: ${risk_status['aggregate_risk']:.2f}/${self.config.aggregate_open_risk}")
        print(f"  Kill Switch: {'🔴 ACTIVE' if risk_status['kill_switch_active'] else '🟢 OK'}")
        print()
    
    def run(self, scan_interval_minutes: int = 15):
        """Run continuous scanning loop"""
        print(f"🚀 Trading Bot started - scanning every {scan_interval_minutes} minutes")
        print(f"🛡️  Agent approval required: {self.config.require_approval}")
        print()
        
        while True:
            try:
                self.run_scan_cycle()
                
                # Save risk state
                self.risk_manager.save_state(self.state_file)
                
                # Wait for next scan
                print(f"⏳ Next scan in {scan_interval_minutes} minutes...")
                time.sleep(scan_interval_minutes * 60)
                
            except KeyboardInterrupt:
                print("\n\n🛑 Trading Bot stopped by user")
                self.risk_manager.save_state(self.state_file)
                break
            except Exception as e:
                print(f"\n❌ Error in scan cycle: {e}")
                print("⏳ Retrying in 5 minutes...")
                time.sleep(300)

def main():
    """Main entry point"""
    bot = TradingBot()
    
    # Run one scan cycle for testing
    bot.run_scan_cycle()
    
    # Uncomment to run continuous scanning:
    # bot.run(scan_interval_minutes=15)

if __name__ == "__main__":
    main()
