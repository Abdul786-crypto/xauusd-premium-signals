"""
Market Structure detection: BOS (Break of Structure), CHOCH (Change of Character).
Multi-timeframe structure analysis for SMC.
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

log = logging.getLogger("market_structure")


@dataclass
class StructurePoint:
    """Key market structure point."""
    price: float
    timestamp: str
    type: str  # 'swing_high', 'swing_low', 'bos', 'choch'
    timeframe: str
    strength: int  # 1-3 (3 = strongest)


class MarketStructureEngine:
    """Detects market structure: swing points, BOS, CHOCH."""

    def __init__(self, config: dict):
        self.min_swing_distance = 5  # candles between swings

    def analyze(self, candles: List[Dict], tf: str = "H1") -> Dict[str, Any]:
        """
        Analyze market structure from candle data.
        
        Returns:
            dict with current structure, key levels, BOS/CHOCH events
        """
        if not candles or len(candles) < self.min_swing_distance + 2:
            return {"error": "Insufficient data", "direction": "NEUTRAL"}

        closes = [c["close"] for c in candles]
        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]

        # Detect swing highs and lows
        swing_highs = self._find_swing_highs(highs)
        swing_lows = self._find_swing_lows(lows)

        # Determine current structure direction
        direction = self._determine_structure_direction(swing_highs, swing_lows, closes)

        # Detect BOS (Break of Structure)
        bos_events = self._detect_bos(swing_highs, swing_lows, highs, lows)

        # Detect CHOCH (Change of Character)
        choch_events = self._detect_choch(swing_highs, swing_lows)

        # Current market structure level
        current_high = swing_highs[-1] if swing_highs else {"price": max(highs[-10:])}
        current_low = swing_lows[-1] if swing_lows else {"price": min(lows[-10:])}

        return {
            "direction": direction,
            "swing_highs": swing_highs[-5:] if len(swing_highs) > 5 else swing_highs,
            "swing_lows": swing_lows[-5:] if len(swing_lows) > 5 else swing_lows,
            "bos": bos_events[-3:] if bos_events else [],
            "choch": choch_events[-3:] if choch_events else [],
            "nearest_swing_high": current_high,
            "nearest_swing_low": current_low,
            "last_price": closes[-1],
            "timeframe": tf,
        }

    def _find_swing_highs(self, highs: List[float]) -> List[Dict]:
        """Find swing high points (higher than n candles on each side)."""
        n = max(2, self.min_swing_distance // 3)
        swings = []
        for i in range(n, len(highs) - n):
            if all(highs[i] > highs[i - j] for j in range(1, n + 1)) and \
               all(highs[i] > highs[i + j] for j in range(1, n + 1)):
                swings.append({"index": i, "price": highs[i], "type": "swing_high"})
        return swings

    def _find_swing_lows(self, lows: List[float]) -> List[Dict]:
        """Find swing low points."""
        n = max(2, self.min_swing_distance // 3)
        swings = []
        for i in range(n, len(lows) - n):
            if all(lows[i] < lows[i - j] for j in range(1, n + 1)) and \
               all(lows[i] < lows[i + j] for j in range(1, n + 1)):
                swings.append({"index": i, "price": lows[i], "type": "swing_low"})
        return swings

    def _determine_structure_direction(self, swing_highs, swing_lows, closes) -> str:
        """Determine if structure is BULLISH, BEARISH, or NEUTRAL."""
        if len(swing_highs) >= 2 and len(swing_lows) >= 2:
            # Higher highs + higher lows = BULLISH
            if (swing_highs[-1]["price"] > swing_highs[-2]["price"] and
                swing_lows[-1]["price"] > swing_lows[-2]["price"]):
                return "BULLISH"

            # Lower highs + lower lows = BEARISH
            if (swing_highs[-1]["price"] < swing_highs[-2]["price"] and
                swing_lows[-1]["price"] < swing_lows[-2]["price"]):
                return "BEARISH"

        # Check EMA bias as fallback
        if len(closes) > 50:
            ema20 = sum(closes[-20:]) / 20
            ema50 = sum(closes[-50:]) / 50
            if closes[-1] > ema20 > ema50:
                return "BULLISH"
            elif closes[-1] < ema20 < ema50:
                return "BEARISH"

        return "NEUTRAL"

    def _detect_bos(self, swing_highs, swing_lows, highs, lows) -> List[Dict]:
        """Detect Breaks of Structure."""
        bos = []
        # Bullish BOS: price breaks above previous swing high
        for sh in swing_highs[-3:]:
            idx = sh["index"]
            if idx + 3 < len(highs) and highs[idx + 3] > sh["price"]:
                bos.append({
                    "type": "BULLISH_BOS",
                    "break_level": sh["price"],
                    "index": idx + 3,
                })
        # Bearish BOS: price breaks below previous swing low
        for sl in swing_lows[-3:]:
            idx = sl["index"]
            if idx + 3 < len(lows) and lows[idx + 3] < sl["price"]:
                bos.append({
                    "type": "BEARISH_BOS",
                    "break_level": sl["price"],
                    "index": idx + 3,
                })
        return bos

    def _detect_choch(self, swing_highs, swing_lows) -> List[Dict]:
        """Detect Changes of Character (trend reversal signals)."""
        choch = []
        if len(swing_highs) >= 2 and len(swing_lows) >= 2:
            # Bullish CHOCH: lower low then higher low (potential reversal up)
            if (swing_lows[-1]["price"] < swing_lows[-2]["price"] and
                swing_highs[-1]["price"] > swing_highs[-2]["price"]):
                choch.append({
                    "type": "BULLISH_CHOCH",
                    "price": swing_lows[-1]["price"],
                })
            # Bearish CHOCH: higher high then lower high (potential reversal down)
            if (swing_highs[-1]["price"] > swing_highs[-2]["price"] and
                swing_lows[-1]["price"] < swing_lows[-2]["price"]):
                choch.append({
                    "type": "BEARISH_CHOCH",
                    "price": swing_highs[-1]["price"],
                })
        return choch
