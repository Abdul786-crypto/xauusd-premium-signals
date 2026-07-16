"""
CHART PATTERNS DETECTION.
Classical technical analysis patterns: Double Top/Bottom,
Head & Shoulders, Triangles, Flags, Wedges.
Setiap pattern punya score sebagai pemberat sinyal.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

log = logging.getLogger("chart_patterns")


@dataclass
class Pattern:
    name: str
    direction: str  # BULLISH / BEARISH
    confidence: int  # 0-100
    price_target: Optional[float] = None
    invalidation: Optional[float] = None
    description: str = ""


class ChartPatternDetector:
    """Deteksi chart pattern klasik — sebagai pemberat score."""

    def __init__(self, config: dict):
        self.config = config
        self.min_pattern_candles = 15

    def detect(self, candles: List[Dict]) -> List[Dict]:
        """Deteksi semua chart pattern yang muncul."""
        if not candles or len(candles) < self.min_pattern_candles:
            return []

        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        closes = [c["close"] for c in candles]

        patterns = []

        # Cari swing highs/lows untuk pattern detection
        swing_highs = self._find_swings(highs, "high")
        swing_lows = self._find_swings(lows, "low")

        # Pattern 1: Double Top / Double Bottom
        dt = self._double_top(swing_highs, highs, closes)
        if dt: patterns.append(dt)

        db = self._double_bottom(swing_lows, lows, closes)
        if db: patterns.append(db)

        # Pattern 2: Head & Shoulders
        hs = self._head_shoulders(swing_highs, swing_lows)
        if hs: patterns.append(hs)

        ihs = self._inv_head_shoulders(swing_highs, swing_lows)
        if ihs: patterns.append(ihs)

        # Pattern 3: Triangle (ascending/descending/symmetric)
        tri = self._triangle_pattern(highs, lows, closes)
        if tri: patterns.append(tri)

        # Pattern 4: Flag / Pennant
        flag = self._flag_pattern(highs, lows, closes)
        if flag: patterns.append(flag)

        return patterns

    def _find_swings(self, prices: List[float], mode: str, window: int = 3) -> List[Dict]:
        """Find swing highs or lows."""
        swings = []
        for i in range(window, len(prices) - window):
            is_swing = True
            for j in range(1, window + 1):
                if mode == "high":
                    if not (prices[i] > prices[i - j] and prices[i] > prices[i + j]):
                        is_swing = False
                        break
                else:
                    if not (prices[i] < prices[i - j] and prices[i] < prices[i + j]):
                        is_swing = False
                        break
            if is_swing:
                swings.append({"index": i, "price": prices[i]})
        return swings

    # ── DOUBLE TOP ──────────────────────────────────────
    def _double_top(self, swing_highs: List[Dict], highs: List[float], 
                    closes: List[float]) -> Optional[Dict]:
        """
        Double Top: 2 swing high sejajar, diikuti breakdown.
        Bearish reversal pattern.
        """
        if len(swing_highs) < 3:
            return None

        # Cari 2 swing high dengan harga hampir sama (dalam 0.2%)
        for i in range(len(swing_highs) - 2):
            sh1 = swing_highs[i]
            for j in range(i + 1, min(i + 5, len(swing_highs))):
                sh2 = swing_highs[j]
                price_diff = abs(sh1["price"] - sh2["price"]) / sh1["price"] * 100
                
                if price_diff < 0.2:  # dalam 0.2%
                    # Validasi: ada breakdown setelahnya
                    neckline = min(
                        min(h[sh1["index"]:sh2["index"]]),
                        min(h[sh2["index"]:])
                    ) if sh1["index"] < sh2["index"] else 0
                    
                    if neckline > 0 and closes[-1] < neckline:
                        target = neckline - (sh1["price"] - neckline)
                        return {
                            "name": "DOUBLE_TOP",
                            "direction": "BEARISH",
                            "confidence": 75 if price_diff < 0.1 else 60,
                            "price_target": round(target, 2),
                            "invalidation": round(max(sh1["price"], sh2["price"]) * 1.005, 2),
                            "description": f"Double Top @ {sh1['price']:.1f}/{sh2['price']:.1f}, breakdown below {neckline:.1f}",
                        }
        return None

    # ── DOUBLE BOTTOM ───────────────────────────────────
    def _double_bottom(self, swing_lows: List[Dict], lows: List[float], 
                        closes: List[float]) -> Optional[Dict]:
        """
        Double Bottom: 2 swing low sejajar, diikuti breakout.
        Bullish reversal pattern.
        """
        if len(swing_lows) < 3:
            return None

        for i in range(len(swing_lows) - 2):
            sl1 = swing_lows[i]
            for j in range(i + 1, min(i + 5, len(swing_lows))):
                sl2 = swing_lows[j]
                price_diff = abs(sl1["price"] - sl2["price"]) / sl1["price"] * 100
                
                if price_diff < 0.2:
                    neckline = max(
                        max(l[sl1["index"]:sl2["index"]]),
                        max(l[sl2["index"]:])
                    ) if sl1["index"] < sl2["index"] else 0
                    
                    if neckline > 0 and closes[-1] > neckline:
                        target = neckline + (neckline - sl1["price"])
                        return {
                            "name": "DOUBLE_BOTTOM",
                            "direction": "BULLISH",
                            "confidence": 75 if price_diff < 0.1 else 60,
                            "price_target": round(target, 2),
                            "invalidation": round(min(sl1["price"], sl2["price"]) * 0.995, 2),
                            "description": f"Double Bottom @ {sl1['price']:.1f}/{sl2['price']:.1f}, breakout above {neckline:.1f}",
                        }
        return None

    # ── HEAD & SHOULDERS ────────────────────────────────
    def _head_shoulders(self, swing_highs: List[Dict], swing_lows: List[Dict]) -> Optional[Dict]:
        """Head & Shoulders — bearish reversal."""
        if len(swing_highs) < 3 or len(swing_lows) < 2:
            return None
        
        for i in range(len(swing_highs) - 2):
            left = swing_highs[i]
            head = swing_highs[i + 1]
            right = swing_highs[i + 2]
            
            if head["price"] > left["price"] and head["price"] > right["price"]:
                # Cek neckline (swing low antara left dan right)
                neck_candidates = [sl for sl in swing_lows 
                                   if sl["index"] > left["index"] and sl["index"] < right["index"]]
                
                if neck_candidates:
                    neckline = max(sl["price"] for sl in neck_candidates)
                    if left["price"] < neckline * 1.02 and right["price"] < neckline * 1.02:
                        target = neckline - (head["price"] - neckline)
                        return {
                            "name": "HEAD_SHOULDERS",
                            "direction": "BEARISH",
                            "confidence": 70,
                            "price_target": round(target, 2),
                            "invalidation": round(head["price"] * 1.01, 2),
                            "description": f"H&S: Left {left['price']:.1f}, Head {head['price']:.1f}, Right {right['price']:.1f}",
                        }
        return None

    # ── INVERSE HEAD & SHOULDERS ────────────────────────
    def _inv_head_shoulders(self, swing_highs: List[Dict], swing_lows: List[Dict]) -> Optional[Dict]:
        """Inverse Head & Shoulders — bullish reversal."""
        if len(swing_lows) < 3 or len(swing_highs) < 2:
            return None
        
        for i in range(len(swing_lows) - 2):
            left = swing_lows[i]
            head = swing_lows[i + 1]
            right = swing_lows[i + 2]
            
            if head["price"] < left["price"] and head["price"] < right["price"]:
                neck_candidates = [sh for sh in swing_highs 
                                   if sh["index"] > left["index"] and sh["index"] < right["index"]]
                
                if neck_candidates:
                    neckline = min(sh["price"] for sh in neck_candidates)
                    if left["price"] > neckline * 0.98 and right["price"] > neckline * 0.98:
                        target = neckline + (neckline - head["price"])
                        return {
                            "name": "INV_HEAD_SHOULDERS",
                            "direction": "BULLISH",
                            "confidence": 70,
                            "price_target": round(target, 2),
                            "invalidation": round(head["price"] * 0.99, 2),
                            "description": f"IH&S: Left {left['price']:.1f}, Head {head['price']:.1f}, Right {right['price']:.1f}",
                        }
        return None

    # ── TRIANGLE ────────────────────────────────────────
    def _triangle_pattern(self, highs: List[float], lows: List[float], 
                           closes: List[float]) -> Optional[Dict]:
        """Ascending/Descending/Symmetric Triangle."""
        recent = min(30, len(highs))
        high_slope = self._linear_regression_slope(highs[-recent:])
        low_slope = self._linear_regression_slope(lows[-recent:])

        # Ascending: higher lows (low_slope > 0), flat highs
        if low_slope > 0.05 and abs(high_slope) < 0.02:
            return {
                "name": "ASCENDING_TRIANGLE",
                "direction": "BULLISH",
                "confidence": 55,
                "description": "Higher lows with resistance at top",
            }
        
        # Descending: lower highs (high_slope < 0), flat lows
        if high_slope < -0.05 and abs(low_slope) < 0.02:
            return {
                "name": "DESCENDING_TRIANGLE",
                "direction": "BEARISH",
                "confidence": 55,
                "description": "Lower highs with support at bottom",
            }

        # Symmetric: converging slopes
        if high_slope < -0.02 and low_slope > 0.02:
            return {
                "name": "SYMMETRIC_TRIANGLE",
                "direction": "NEUTRAL",
                "confidence": 45,
                "description": "Converging highs and lows — breakout pending",
            }

        return None

    # ── FLAG ────────────────────────────────────────────
    def _flag_pattern(self, highs: List[float], lows: List[float], 
                       closes: List[float]) -> Optional[Dict]:
        """Bullish/Bearish Flag — strong momentum pause."""
        recent = min(20, len(closes))
        if recent < 10:
            return None

        # Cek momentum sebelumnya (5 candle pertama vs 5 terakhir)
        first5 = closes[-recent:-recent+5] if recent >= 5 else closes[:5]
        last5 = closes[-5:]
        
        if len(first5) < 5 or len(last5) < 5:
            return None
        
        first_avg = sum(first5) / 5
        last_avg = sum(last5) / 5
        first_trend = first_avg - (closes[-recent] if recent < len(closes) else closes[0])
        last_trend = closes[-1] - last_avg

        # Bullish flag: strong uptrend lalu konsolidasi minor
        if first_trend > 0 and abs(last_trend) < abs(first_trend) * 0.3:
            return {
                "name": "BULLISH_FLAG",
                "direction": "BULLISH",
                "confidence": 60,
                "description": "Strong upmove followed by shallow consolidation",
            }
        
        # Bearish flag: strong downtrend lalu konsolidasi minor
        if first_trend < 0 and abs(last_trend) < abs(first_trend) * 0.3:
            return {
                "name": "BEARISH_FLAG",
                "direction": "BEARISH",
                "confidence": 60,
                "description": "Strong downmove followed by shallow consolidation",
            }

        return None

    @staticmethod
    def _linear_regression_slope(values: List[float]) -> float:
        """Slope dari linear regression."""
        n = len(values)
        if n < 2:
            return 0
        x_avg = (n - 1) / 2
        y_avg = sum(values) / n
        numerator = sum((i - x_avg) * (v - y_avg) for i, v in enumerate(values))
        denominator = sum((i - x_avg) ** 2 for i in range(n))
        return numerator / denominator if denominator != 0 else 0
