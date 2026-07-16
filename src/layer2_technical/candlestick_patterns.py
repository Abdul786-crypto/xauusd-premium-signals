"""
CANDLESTICK PATTERNS — Deteksi pola bullish/bearish.
Single, double, dan triple candle patterns.
Digunakan sebagai pemberat score sinyal (bukan primary driver).
Setiap pola punya score -100 (bearish kuat) s.d +100 (bullish kuat).
"""
import logging
from typing import List, Dict, Any, Optional, Tuple

log = logging.getLogger("candle_patterns")


class CandlestickPatternDetector:
    """
    Deteksi candlestick pattern dengan scoring.
    Output: list pattern + aggregate bullish/bearish score.
    """

    def __init__(self, config: dict):
        self.config = config

    def detect_all(self, candles: List[Dict]) -> Dict[str, Any]:
        """Deteksi semua candlestick pattern dan aggregate score."""
        if not candles or len(candles) < 5:
            return {"patterns": [], "aggregate_score": 0, "bias": "NEUTRAL"}

        patterns = []
        
        # Proses tiap candle (single patterns) dan pairs (multi-candle)
        for i in range(len(candles)):
            pattern = self._detect_single(candles, i)
            if pattern:
                patterns.append(pattern)

        for i in range(1, len(candles)):
            pattern = self._detect_double(candles, i)
            if pattern:
                patterns.append(pattern)

        for i in range(2, len(candles)):
            pattern = self._detect_triple(candles, i)
            if pattern:
                patterns.append(pattern)

        # Aggregate score
        total_score = sum(p["score"] for p in patterns)
        pattern_count = len(patterns)

        # Bias
        if total_score > 20:
            bias = "BULLISH"
        elif total_score < -20:
            bias = "BEARISH"
        else:
            bias = "NEUTRAL"

        return {
            "patterns": patterns[-5:],  # 5 pattern terbaru
            "aggregate_score": total_score,
            "bias": bias,
            "pattern_count": pattern_count,
            "total_bullish_score": sum(p["score"] for p in patterns if p["score"] > 0),
            "total_bearish_score": abs(sum(p["score"] for p in patterns if p["score"] < 0)),
        }

    # ── SINGLE CANDLE PATTERNS ──────────────────────────
    def _detect_single(self, candles: List[Dict], i: int) -> Optional[Dict]:
        """Deteksi single candle patterns."""
        c = candles[i]
        o, h, l, cl = c["open"], c["high"], c["low"], c["close"]
        body = abs(cl - o)
        upper_wick = h - max(o, cl)
        lower_wick = min(o, cl) - l
        total_range = h - l

        if total_range == 0:
            return None

        upper_pct = upper_wick / total_range * 100
        lower_pct = lower_wick / total_range * 100
        body_pct = body / total_range * 100
        is_bullish = cl > o

        # ── DOJI ── (body sangat kecil)
        if body_pct < 5 and total_range > 0:
            # Doji setelah trend panjang bisa sinyal reversal
            return {
                "name": "DOJI",
                "score": 0,  # netral sendiri, konfirmasi diperlukan
                "confidence": 40,
                "description": f"Doji (body {body_pct:.0f}%) — indecision",
            }

        # ── HAMMER ── (body kecil, lower wick panjang, upper wick pendek)
        if lower_pct > 60 and upper_pct < 10 and body_pct < 40 and not is_bullish:
            return {
                "name": "HAMMER",
                "score": 30,
                "confidence": 55,
                "description": f"Hammer (lower wick {lower_pct:.0f}%) — potential reversal up",
            }

        # ── SHOOTING STAR ── (body kecil, upper wick panjang, lower wick pendek)
        if upper_pct > 60 and lower_pct < 10 and body_pct < 40 and is_bullish:
            return {
                "name": "SHOOTING_STAR",
                "score": -30,
                "confidence": 55,
                "description": f"Shooting Star (upper wick {upper_pct:.0f}%) — potential reversal down",
            }

        # ── INVERTED HAMMER ── (body kecil, upper wick panjang, bullish)
        if upper_pct > 60 and lower_pct < 10 and body_pct < 40 and not is_bullish:
            return {
                "name": "INVERTED_HAMMER",
                "score": 20,
                "confidence": 45,
                "description": "Inverted Hammer — potential reversal up (needs confirmation)",
            }

        # ── MARUBOZU ── (body hampir = total range, wick minimal)
        if body_pct > 90 and total_range > 0:
            if is_bullish:
                return {
                    "name": "MARUBOZU_BULLISH",
                    "score": 25,
                    "confidence": 60,
                    "description": f"Bullish Marubozu (body {body_pct:.0f}%) — strong buying",
                }
            else:
                return {
                    "name": "MARUBOZU_BEARISH",
                    "score": -25,
                    "confidence": 60,
                    "description": f"Bearish Marubozu (body {body_pct:.0f}%) — strong selling",
                }

        # ── SPINNING TOP ── (body sedang, wick seimbang)
        if 30 < body_pct < 60 and upper_pct > 20 and lower_pct > 20:
            return {
                "name": "SPINNING_TOP",
                "score": 0,
                "confidence": 30,
                "description": "Spinning Top — indecision, consolidation",
            }

        return None

    # ── DOUBLE CANDLE PATTERNS ──────────────────────────
    def _detect_double(self, candles: List[Dict], i: int) -> Optional[Dict]:
        """Deteksi 2-candle patterns."""
        if i < 1:
            return None

        c1, c2 = candles[i - 1], candles[i]
        
        def body(c): return abs(c["close"] - c["open"])
        def bullish(c): return c["close"] > c["open"]
        def bearish(c): return c["close"] < c["open"]
        def range_pct(c): return body(c) / (c["high"] - c["low"]) * 100 if c["high"] - c["low"] > 0 else 0

        # ── BULLISH ENGULFING ──
        if (bearish(c1) and bullish(c2) and 
            c2["open"] < c1["close"] and c2["close"] > c1["open"]):
            return {
                "name": "BULLISH_ENGULFING",
                "score": 40,
                "confidence": 70,
                "description": f"Bullish Engulfing @ {c2['close']:.1f} — strong reversal up",
            }

        # ── BEARISH ENGULFING ──
        if (bullish(c1) and bearish(c2) and
            c2["open"] > c1["close"] and c2["close"] < c1["open"]):
            return {
                "name": "BEARISH_ENGULFING",
                "score": -40,
                "confidence": 70,
                "description": f"Bearish Engulfing @ {c2['close']:.1f} — strong reversal down",
            }

        # ── BULLISH HARAMI ──
        if (bearish(c1) and bullish(c2) and
            c2["open"] > c1["close"] and c2["close"] < c1["open"] and
            range_pct(c2) < range_pct(c1) * 0.6):
            return {
                "name": "BULLISH_HARAMI",
                "score": 20,
                "confidence": 50,
                "description": "Bullish Harami — potential reversal up",
            }

        # ── BEARISH HARAMI ──
        if (bullish(c1) and bearish(c2) and
            c2["open"] < c1["close"] and c2["close"] > c1["open"] and
            range_pct(c2) < range_pct(c1) * 0.6):
            return {
                "name": "BEARISH_HARAMI",
                "score": -20,
                "confidence": 50,
                "description": "Bearish Harami — potential reversal down",
            }

        # ── PIERCING LINE ──
        if (bearish(c1) and bullish(c2) and
            c2["open"] < c1["low"] and
            c2["close"] > (c1["open"] + c1["close"]) / 2 and
            c2["close"] < c1["open"]):
            return {
                "name": "PIERCING_LINE",
                "score": 30,
                "confidence": 60,
                "description": f"Piercing Line @ {c2['close']:.1f} — bullish reversal",
            }

        # ── DARK CLOUD COVER ──
        if (bullish(c1) and bearish(c2) and
            c2["open"] > c1["high"] and
            c2["close"] < (c1["open"] + c1["close"]) / 2 and
            c2["close"] > c1["open"]):
            return {
                "name": "DARK_CLOUD_COVER",
                "score": -30,
                "confidence": 60,
                "description": f"Dark Cloud Cover @ {c2['close']:.1f} — bearish reversal",
            }

        # ── TWEETER / DOJI STAR ──
        if (body(c1) > 0 and range_pct(c1) > 50 and
            range_pct(c2) < 10 and total_range(c2) > 0):
            if bearish(c1):
                return {"name": "MORNING_DOJI_STAR_PRECURSOR", "score": 25, "confidence": 45,
                        "description": "Doji after bearish candle — watch for morning star"}
            else:
                return {"name": "EVENING_DOJI_STAR_PRECURSOR", "score": -25, "confidence": 45,
                        "description": "Doji after bullish candle — watch for evening star"}

        return None

    # ── TRIPLE CANDLE PATTERNS ──────────────────────────
    def _detect_triple(self, candles: List[Dict], i: int) -> Optional[Dict]:
        """Deteksi 3-candle patterns."""
        if i < 2:
            return None

        c1, c2, c3 = candles[i - 2], candles[i - 1], candles[i]

        def body(c): return abs(c["close"] - c["open"])
        def bullish(c): return c["close"] > c["open"]
        def bearish(c): return c["close"] < c["open"]

        # ── MORNING STAR ──
        if (bearish(c1) and 
            body(c2) < body(c1) * 0.3 and body(c2) < body(c3) * 0.3 and
            bullish(c3) and
            c3["close"] > (c1["open"] + c1["close"]) / 2):
            return {
                "name": "MORNING_STAR",
                "score": 50,
                "confidence": 75,
                "description": "Morning Star — strong bullish reversal",
            }

        # ── EVENING STAR ──
        if (bullish(c1) and
            body(c2) < body(c1) * 0.3 and body(c2) < body(c3) * 0.3 and
            bearish(c3) and
            c3["close"] < (c1["open"] + c1["close"]) / 2):
            return {
                "name": "EVENING_STAR",
                "score": -50,
                "confidence": 75,
                "description": "Evening Star — strong bearish reversal",
            }

        # ── THREE WHITE SOLDIERS ──
        if all(bullish(c) for c in [c1, c2, c3]):
            bodies = [body(c) for c in [c1, c2, c3]]
            avg_body = sum(bodies) / 3
            
            # Setiap candle open dalam tubuh sebelumnya
            if (c2["open"] > c1["open"] and c2["close"] > c1["close"] and
                c3["open"] > c2["open"] and c3["close"] > c2["close"] and
                all(b > avg_body * 0.7 for b in bodies)):
                return {
                    "name": "THREE_WHITE_SOLDIERS",
                    "score": 40,
                    "confidence": 65,
                    "description": "Three White Soldiers — sustained bullish momentum",
                }

        # ── THREE BLACK CROWS ──
        if all(bearish(c) for c in [c1, c2, c3]):
            bodies = [body(c) for c in [c1, c2, c3]]
            avg_body = sum(bodies) / 3
            
            if (c2["open"] < c1["open"] and c2["close"] < c1["close"] and
                c3["open"] < c2["open"] and c3["close"] < c2["close"] and
                all(b > avg_body * 0.7 for b in bodies)):
                return {
                    "name": "THREE_BLACK_CROWS",
                    "score": -40,
                    "confidence": 65,
                    "description": "Three Black Crows — sustained bearish momentum",
                }

        # ── THREE INSIDE UP ──
        if (bearish(c1) and bullish(c2) and bullish(c3) and
            c2["close"] < c1["open"] and  # inside bar
            c2["close"] > c1["close"] and
            c3["close"] > c2["close"]):
            return {
                "name": "THREE_INSIDE_UP",
                "score": 35,
                "confidence": 60,
                "description": "Three Inside Up — bullish reversal",
            }

        # ── THREE INSIDE DOWN ──
        if (bullish(c1) and bearish(c2) and bearish(c3) and
            c2["close"] > c1["open"] and
            c2["close"] < c1["close"] and
            c3["close"] < c2["close"]):
            return {
                "name": "THREE_INSIDE_DOWN",
                "score": -35,
                "confidence": 60,
                "description": "Three Inside Down — bearish reversal",
            }

        return None


def total_range(c):
    """Helper: total range candle."""
    return c["high"] - c["low"]
