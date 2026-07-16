"""
Smart Money Concepts (SMC) Engine:
- Order Blocks (OB) detection
- Fair Value Gaps (FVG) detection
- Liquidity Pools identification
- Premium/Discount Zones
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

log = logging.getLogger("smc_engine")


class SMCEngine:
    """SMC analysis: Order Blocks, FVGs, Liquidity, Premium/Discount."""

    def __init__(self, config: dict):
        self.config = config

    def analyze(self, candles: List[Dict], structure: Dict) -> Dict[str, Any]:
        """Run full SMC analysis."""
        if not candles or len(candles) < 20:
            return {"error": "Insufficient data"}

        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        closes = [c["close"] for c in candles]
        opens = [c["open"] for c in candles]

        return {
            "order_blocks": self._find_order_blocks(candles, highs, lows, closes, opens),
            "fair_value_gaps": self._find_fvg(candles, highs, lows),
            "liquidity_pools": self._find_liquidity_pools(highs, lows),
            "premium_discount_zone": self._calc_premium_discount(closes[-1], highs, lows),
            "mitigation_status": self._check_mitigation(candles, structure),
        }

    def _find_order_blocks(self, candles, highs, lows, closes, opens) -> List[Dict]:
        """Find Bullish and Bearish Order Blocks."""
        obs = []
        for i in range(2, len(candles) - 2):
            # Bullish OB: last bearish candle before strong upward move
            if closes[i] < opens[i] and closes[i+1] > opens[i+1] and closes[i+2] > opens[i+2]:
                obs.append({
                    "type": "BULLISH_OB",
                    "zone_high": highs[i],
                    "zone_low": lows[i],
                    "mitigated": False,
                    "strength": min(5, int((closes[i+1] - opens[i+1]) / (highs[i] - lows[i] + 0.01) * 10)),
                })
            # Bearish OB: last bullish candle before strong downward move
            if closes[i] > opens[i] and closes[i+1] < opens[i+1] and closes[i+2] < opens[i+2]:
                obs.append({
                    "type": "BEARISH_OB",
                    "zone_high": highs[i],
                    "zone_low": lows[i],
                    "mitigated": False,
                    "strength": min(5, int((opens[i+1] - closes[i+1]) / (highs[i] - lows[i] + 0.01) * 10)),
                })
        return obs[-8:] if len(obs) > 8 else obs

    def _find_fvg(self, candles, highs, lows) -> List[Dict]:
        """Find Fair Value Gaps (inefficiencies)."""
        fvgs = []
        for i in range(1, len(candles) - 1):
            # Bullish FVG: gap between previous high and current low
            if lows[i+1] > highs[i-1]:
                fvgs.append({
                    "type": "BULLISH_FVG",
                    "gap_high": lows[i+1],
                    "gap_low": highs[i-1],
                    "filled": False,
                    "size": round(lows[i+1] - highs[i-1], 2),
                })
            # Bearish FVG: gap between previous low and current high
            if highs[i+1] < lows[i-1]:
                fvgs.append({
                    "type": "BEARISH_FVG",
                    "gap_high": lows[i-1],
                    "gap_low": highs[i+1],
                    "filled": False,
                    "size": round(lows[i-1] - highs[i+1], 2),
                })
        return fvgs[-5:] if len(fvgs) > 5 else fvgs

    def _find_liquidity_pools(self, highs, lows) -> Dict[str, Any]:
        """Identify buy-side and sell-side liquidity pools."""
        recent_highs = highs[-30:] if len(highs) > 30 else highs
        recent_lows = lows[-30:] if len(lows) > 30 else lows

        buy_side = []
        sell_side = []

        # Cluster highs (potential buy-side stops above)
        if len(recent_highs) > 3:
            avg_high = sum(recent_highs) / len(recent_highs)
            for h in recent_highs:
                if h > avg_high * 1.005:
                    buy_side.append(h)

        # Cluster lows (potential sell-side stops below)
        if len(recent_lows) > 3:
            avg_low = sum(recent_lows) / len(recent_lows)
            for lw in recent_lows:
                if lw < avg_low * 0.995:
                    sell_side.append(lw)

        return {
            "buy_side_liquidity": max(buy_side) if buy_side else None,
            "sell_side_liquidity": min(sell_side) if sell_side else None,
            "buy_side_cluster": buy_side[-3:] if buy_side else [],
            "sell_side_cluster": sell_side[-3:] if sell_side else [],
        }

    def _calc_premium_discount(self, current_price, highs, lows) -> Dict[str, float]:
        """Calculate Premium/Discount zones using Fib 0.5 midpoint."""
        swing_high = max(highs[-30:]) if len(highs) >= 30 else max(highs)
        swing_low = min(lows[-30:]) if len(lows) >= 30 else min(lows)
        midpoint = (swing_high + swing_low) / 2

        # Premium: above midpoint (sell zone)
        # Discount: below midpoint (buy zone)
        zone = "DISCOUNT" if current_price < midpoint else "PREMIUM"
        ratio = (current_price - swing_low) / (swing_high - swing_low + 0.01)

        return {
            "zone": zone,
            "midpoint": round(midpoint, 2),
            "swing_high": round(swing_high, 2),
            "swing_low": round(swing_low, 2),
            "ratio": round(ratio, 3),
            "fib_0_618": round(swing_low + (swing_high - swing_low) * 0.618, 2),
            "fib_0_382": round(swing_low + (swing_high - swing_low) * 0.382, 2),
        }

    def _check_mitigation(self, candles, structure) -> List[Dict]:
        """Check if any OBs or FVGs have been mitigated (price has touched them)."""
        return []  # Simplified — will be tracked in real-time data flow
