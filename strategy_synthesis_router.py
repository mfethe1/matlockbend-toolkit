#!/usr/bin/env python3
"""
strategy_synthesis_router.py

Defines execution-ready trade plans from layered signals.
This is the concrete 'strategy synthesis' step that converts stack names -> orders.
"""
from __future__ import annotations

import json

# optional dependency: use the stack engine from signal_stacking_lab
from signal_stacking_lab import SignalStackEngine


# Quant-style execution primitives
class TradePlan:
    def __init__(self, stack: str, direction: str, size_mult: float, confidence: float,
                 entry: str, exits: list[dict], notes: str):
        self.stack = stack
        self.direction = direction
        self.size_mult = size_mult
        self.confidence = confidence
        self.entry = entry
        self.exits = exits
        self.notes = notes

    def to_dict(self):
        return {
            'stack': self.stack,
            'direction': self.direction,
            'size_mult': self.size_mult,
            'confidence': self.confidence,
            'entry': self.entry,
            'exits': self.exits,
            'notes': self.notes,
        }


class StrategySynthesis:
    """Deterministic mapping from stack signal -> execution plan."""
    def synthesize(self, stack: str, confidence: float, size_mult: float, layers: dict) -> TradePlan:
        # High-conviction long with layered confirmation
        if stack == 'STACK_UW_FLOW_INSIDER_SOCIAL_BREAKOUT_LONG':
            return TradePlan(
                stack=stack,
                direction='LONG',
                size_mult=min(1.5, max(0.5, 0.9 + confidence)),
                confidence=confidence,
                entry='BUY on momentum confirmation: retest 20D high OR first close over VWAP breakout',
                exits=[
                    {'name': 'scale_out_1', 'rule': 'take 40% at +1R, trail 1R'},
                    {'name': 'time', 'rule': 'close by T+5 if no progress'}
                ],
                notes='Use options flow + insider + social + technical alignment.'
            )

        if stack == 'STACK_COT_REVERSION_LONG':
            return TradePlan(
                stack=stack, direction='LONG', size_mult=min(1.2, 0.9 + 0.6 * confidence),
                confidence=confidence,
                entry='BUY dip on underperformed wick rejection after pullback; only if COT still extreme short',
                exits=[
                    {'name': 'riskoff', 'rule': 'hard stop at 1.2R'},
                    {'name': 'trend_fail', 'rule': 'exit if flow + sentiment flip below -0.2'}
                ],
                notes='COT extreme short used as regime prior only.'
            )

        if stack == 'STACK_COT_REVERSION_SHORT':
            return TradePlan(
                stack=stack, direction='SHORT', size_mult=min(1.15, 0.8 + 0.5 * confidence),
                confidence=confidence,
                entry='SELL / buy put spread on failed resistance reclaim with flow confirmation',
                exits=[
                    {'name': 'riskoff', 'rule': 'hard stop at 1R'},
                    {'name': 'time', 'rule': 'exit by T+4 if no follow-through'}
                ],
                notes='COT extreme long + bearish continuation profile.'
            )

        if stack == 'STACK_SENTIMENT_FLOW_CONTINUATION_LONG':
            return TradePlan(
                stack=stack, direction='LONG', size_mult=1.0,
                confidence=confidence,
                entry='Trend continuation after positive macro-news and flow impulse',
                exits=[{'name': 'momentum', 'rule': 'reduce exposure at sentiment/flow mean-reversion'}],
                notes='Medium-conviction continuation only.'
            )

        if stack == 'STACK_SENTIMENT_FLOW_CONTINUATION_SHORT':
            return TradePlan(
                stack=stack, direction='SHORT', size_mult=1.0,
                confidence=confidence,
                entry='Retest resistance + fading social negativity + increasing put skew',
                exits=[{'name': 'mean_reversion', 'rule': 'cover if fear-complacency flips positive'}],
                notes='Medium-conviction continuation only.'
            )

        if stack in ('DIVERGENCE_FADE', 'WAIT_RANGE', 'WAIT_NOISE'):
            return TradePlan(
                stack=stack,
                direction='FLAT',
                size_mult=0.0,
                confidence=confidence,
                entry='NO TRADE',
                exits=[{'name': 'none', 'rule': 'stand down; reassess on next candle'}],
                notes=f'No new edge. Blockers/contradictions active. {layers.get("REASON","")}'
            )

        if stack == 'TREND_LONG':
            return TradePlan(
                stack=stack, direction='LONG', size_mult=0.9,
                confidence=confidence,
                entry='Directional long with weaker conviction; smaller size',
                exits=[{'name': 'vol_throttle', 'rule': 'if flow diverges > 2 bars, cut half'}],
                notes='Use only if broad risk model allows.'
            )

        if stack == 'TREND_SHORT':
            return TradePlan(
                stack=stack, direction='SHORT', size_mult=0.9,
                confidence=confidence,
                entry='Directional short with weaker conviction',
                exits=[{'name': 'vol_throttle', 'rule': 'if social turns bullish and closes above VWAP, reduce'}],
                notes='Use only if risk model allows.'
            )

        return TradePlan(
            stack='UNKNOWN', direction='FLAT', size_mult=0.0, confidence=0.0,
            entry='NO TRADE',
            exits=[{'name': 'none', 'rule': 'collect more data'}],
            notes='Fallback due unrecognized stack.'
        )


def run_once():
    engine = SignalStackEngine()
    snap = engine.run_once()
    layers = snap['layers']

    syn = StrategySynthesis()
    plan = syn.synthesize(snap['stack'], snap['confidence'], snap['size_mult'], {'REASON': snap.get('reason', '')})

    out = {
        'stack': snap['stack'],
        'size_mult_input': snap['size_mult'],
        'confidence_input': snap['confidence'],
        'reason': snap['reason'],
        'trade_plan': plan.to_dict(),
        'roll_corr': snap['roll_corr'],
        'samples': snap['samples'],
        'sample_layers': {k: v['value'] for k, v in layers.items()}
    }
    return out


if __name__ == '__main__':
    print(json.dumps(run_once(), indent=2))
