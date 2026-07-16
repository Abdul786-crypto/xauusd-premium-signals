"""
Risk Engine: Calculates Stop Loss, Take Profit, Position Size.
Single TP/SL — institutional grade with structural levels.
"""
import logging
from typing import Dict, Any, Optional

log = logging.getLogger("risk_engine")


class RiskEngine:
    """Calculates risk parameters for each signal."""

    def __init__(self, config: dict):
        cfg = config.get("risk", {})
        self.max_risk_pct = cfg.get("max_risk_pct", 1.5)
        self.max_concurrent = cfg.get("max_concurrent", 3)
        self.min_rr = cfg.get("min_rr", 2.5)
        self.default_rr = cfg.get("default_rr", 3.0)
        self.sl_buffer = cfg.get("sl_buffer_atr_multiple", 1.5)
        self.trail_after = cfg.get("trail_after_rr", 1.5)

    def calculate(self, candidate: Dict, data: Dict) -> Dict[str, Any]:
        """Calculate SL, TP, and position sizing for a signal."""
        direction = candidate.get("direction", "BUY").split("_")[0]
        entry = candidate.get("entry_price", 0)
        technical = candidate  # contains technical data

        if not entry:
            return {"error": "No entry price"}

        # Get ATR for dynamic SL calculation
        atr = self._get_atr(data)
        technical_tf = data.get("timeframes", {}).get("M15", {})
        indicators = technical_tf.get("indicators", {})
        atr_value = indicators.get("atr", {}).get("value", atr)

        if atr_value <= 0:
            atr_value = 5  # Fallback: $5 ATR for XAUUSD

        # Calculate SL based on structure + ATR buffer
        sl, sl_reason = self._calculate_sl(candidate, data, direction, atr_value)
        sl_distance = abs(entry - sl)

        # Calculate TP based on R:R target
        tp = self._calculate_tp(entry, sl, direction)
        tp_distance = abs(tp - entry)

        # Calculate R:R
        rr = tp_distance / sl_distance if sl_distance > 0 else 0

        # Validate minimum R:R
        if rr < self.min_rr:
            log.warning(f"⚠️ R:R {rr:.2f} below minimum {self.min_rr}")
            return {"error": f"R:R {rr:.2f} too low", "rr": rr}

        return {
            "entry": round(entry, 2),
            "stop_loss": round(sl, 2),
            "take_profit": round(tp, 2),
            "sl_distance_pips": round(sl_distance * 10, 1),
            "tp_distance_pips": round(tp_distance * 10, 1),
            "rr": round(rr, 2),
            "sl_reason": sl_reason,
            "atr_at_entry": round(atr_value, 2),
            "risk_pct": self.max_risk_pct,
            "position_size_units": 1,  # Calculated by position_sizing module
            "max_concurrent": self.max_concurrent,
            "trail_after_rr": self.trail_after,
        }

    def _calculate_sl(self, candidate: Dict, data: Dict, direction: str, atr: float) -> tuple:
        """Calculate structural stop loss level."""
        technical = data.get("timeframes", {})

        if direction == "BUY" or direction == "BULLISH":
            # Structure low below entry
            h4_structure = technical.get("H4", {}).get("structure", {})
            nearest_low = h4_structure.get("nearest_swing_low", {}).get("price", 0)

            if nearest_low and nearest_low < candidate.get("entry_price", 0):
                sl = nearest_low - atr * 0.5  # Buffer below structure
                return round(sl, 2), f"Below H4 swing low {nearest_low}"
            else:
                return round(candidate.get("entry_price", 0) - atr * 1.5, 2), f"ATR-based ({atr:.1f} × 1.5)"

        else:
            # Structure high above entry
            h4_structure = technical.get("H4", {}).get("structure", {})
            nearest_high = h4_structure.get("nearest_swing_high", {}).get("price", 0)

            if nearest_high and nearest_high > candidate.get("entry_price", 0):
                sl = nearest_high + atr * 0.5
                return round(sl, 2), f"Above H4 swing high {nearest_high}"
            else:
                return round(candidate.get("entry_price", 0) + atr * 1.5, 2), f"ATR-based ({atr:.1f} × 1.5)"

    def _calculate_tp(self, entry: float, sl: float, direction: str) -> float:
        """Calculate take profit at R:R target."""
        sl_distance = abs(entry - sl)
        tp_distance = sl_distance * self.default_rr

        if direction == "BUY" or direction == "BULLISH":
            return round(entry + tp_distance, 2)
        else:
            return round(entry - tp_distance, 2)

    def _get_atr(self, data: Dict) -> float:
        """Fallback ATR calculation."""
        candles = data.get("candles", [])
        if len(candles) < 15:
            return 5.0

        highs = [c["high"] for c in candles[-15:]]
        lows = [c["low"] for c in candles[-15:]]
        closes = [c["close"] for c in candles[-15:]]

        trs = []
        for i in range(1, len(highs)):
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]), abs(lows[i] - closes[i-1]))
            trs.append(tr)

        return sum(trs) / len(trs) if trs else 5.0
