"""
Market Profile / TPO (Time Price Opportunity) analysis.
Value Area, POC, single prints, balance/imbalance days.
"""
import logging
from typing import List, Dict, Any
from collections import Counter

log = logging.getLogger("market_profile")


class MarketProfile:
    """Market Profile analysis for XAUUSD."""

    def __init__(self, config: dict):
        self.config = config

    def analyze(self, candles: List[Dict]) -> Dict[str, Any]:
        """Run Market Profile analysis."""
        if not candles or len(candles) < 24:
            return {"error": "Insufficient data"}

        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        closes = [c["close"] for c in candles]

        # Calculate TPO distribution
        price_range = max(highs) - min(lows)
        tick_size = price_range / 24 if price_range > 0 else 1  # 24 price levels

        tpo = Counter()
        for c in candles:
            level = int((c["close"] - min(lows)) / (tick_size + 0.01))
            tpo[level] += 1

        # Find POC (Point of Control)
        if not tpo:
            return {"error": "No TPO data"}

        poc_level = tpo.most_common(1)[0][0]
        poc_price = min(lows) + poc_level * tick_size

        # Value Area (70% of volume)
        total_tpo = sum(tpo.values())
        sorted_levels = sorted(tpo.items(), key=lambda x: x[1], reverse=True)
        cumulative = 0
        va_levels = []
        for level, count in sorted_levels:
            cumulative += count
            va_levels.append(level)
            if cumulative / total_tpo >= 0.70:
                break

        vah = min(lows) + max(va_levels) * tick_size if va_levels else max(highs)
        val = min(lows) + min(va_levels) * tick_size if va_levels else min(lows)

        # Balance vs Imbalance
        current_idx = int((closes[-1] - min(lows)) / (tick_size + 0.01))
        in_value_area = val <= closes[-1] <= vah

        return {
            "poc": round(poc_price, 2),
            "vah": round(vah, 2),
            "val": round(val, 2),
            "value_area_width": round(vah - val, 2),
            "in_value_area": in_value_area,
            "market_type": "BALANCE" if in_value_area else "IMBALANCE",
            "tpo_count": total_tpo,
        }
