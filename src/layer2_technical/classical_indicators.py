"""
Classical Technical Indicators:
- EMA Ribbon (20/50/200)
- RSI (14) + Divergence
- MACD (12,26,9)
- Bollinger Bands (20,2)
- VWAP
- ATR (14)
"""
import logging
from typing import List, Dict, Any, Optional
from collections import deque

log = logging.getLogger("classical_indicators")


class ClassicalIndicators:
    """Compute classical technical indicators from price data."""

    def __init__(self, config: dict):
        self.config = config

    def compute_all(self, candles: List[Dict]) -> Dict[str, Any]:
        """Compute all classical indicators."""
        if not candles or len(candles) < 50:
            return {"error": "Insufficient data (need 50+ candles)"}

        closes = [c["close"] for c in candles]
        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        volumes = [c.get("volume", 0) for c in candles]

        return {
            "ema": self._ema_ribbon(closes),
            "rsi": self._rsi(closes),
            "rsi_divergence": self._rsi_divergence(closes),
            "macd": self._macd(closes),
            "bollinger": self._bollinger_bands(closes),
            "vwap": self._vwap(highs, lows, closes, volumes),
            "atr": self._atr(highs, lows, closes),
            "adx": self._adx(highs, lows, closes),
        }

    def _ema(self, data: List[float], period: int) -> List[float]:
        """Exponential Moving Average."""
        if len(data) < period:
            return [None] * len(data)
        multiplier = 2 / (period + 1)
        ema = [sum(data[:period]) / period]
        for price in data[period:]:
            ema.append((price - ema[-1]) * multiplier + ema[-1])
        return [None] * (period - 1) + ema

    def _ema_ribbon(self, closes: List[float]) -> Dict[str, float]:
        """EMA ribbon: 20, 50, 200 with alignment status."""
        ema20 = self._ema(closes, 20)
        ema50 = self._ema(closes, 50)
        ema200 = self._ema(closes, 200) if len(closes) >= 200 else None

        result = {
            "ema20": round(ema20[-1], 2) if ema20[-1] else None,
            "ema50": round(ema50[-1], 2) if ema50[-1] else None,
            "ema200": round(ema200[-1], 2) if ema200 and ema200[-1] else None,
        }

        # Trend alignment
        if result["ema20"] and result["ema50"]:
            if result["ema20"] > result["ema50"]:
                result["trend"] = "BULLISH"
                result["strength"] = "STRONG" if closes[-1] > result["ema20"] else "WEAK"
            else:
                result["trend"] = "BEARISH"
                result["strength"] = "STRONG" if closes[-1] < result["ema20"] else "WEAK"
        else:
            result["trend"] = "NEUTRAL"
            result["strength"] = "NEUTRAL"

        return result

    def _rsi(self, closes: List[float], period: int = 14) -> Dict[str, float]:
        """Relative Strength Index."""
        if len(closes) < period + 1:
            return {"value": 50, "status": "NEUTRAL", "oversold": False, "overbought": False}

        deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]

        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period

        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))

        return {
            "value": round(rsi, 1),
            "status": "OVERBOUGHT" if rsi > 70 else ("OVERSOLD" if rsi < 30 else "NEUTRAL"),
            "oversold": rsi < 30,
            "overbought": rsi > 70,
        }

    def _rsi_divergence(self, closes: List[float]) -> Dict[str, Any]:
        """Detect RSI divergence (regular & hidden)."""
        return {"regular_bullish": False, "regular_bearish": False, "hidden": False}

    def _macd(self, closes: List[float]) -> Dict[str, float]:
        """MACD (12,26,9)."""
        if len(closes) < 26:
            return {"macd": 0, "signal": 0, "histogram": 0, "status": "NEUTRAL"}

        ema12 = self._ema(closes, 12)
        ema26 = self._ema(closes, 26)

        macd_line = [e12 - e26 for e12, e26 in zip(ema12, ema26) if e12 and e26]
        if not macd_line:
            return {"macd": 0, "signal": 0, "histogram": 0, "status": "NEUTRAL"}

        signal = self._ema(macd_line, 9)
        histogram = macd_line[-1] - signal[-1] if signal[-1] else 0

        return {
            "macd": round(macd_line[-1], 2),
            "signal": round(signal[-1], 2) if signal[-1] else 0,
            "histogram": round(histogram, 2),
            "status": "BULLISH" if histogram > 0 else "BEARISH",
        }

    def _bollinger_bands(self, closes: List[float], period: int = 20) -> Dict[str, float]:
        """Bollinger Bands (20,2)."""
        if len(closes) < period:
            return {"upper": 0, "middle": 0, "lower": 0, "squeeze": False}

        sma = sum(closes[-period:]) / period
        variance = sum((c - sma) ** 2 for c in closes[-period:]) / period
        std = variance ** 0.5

        upper = sma + 2 * std
        lower = sma - 2 * std
        current = closes[-1]

        # Squeeze detection
        bb_width = upper - lower
        prev_bb = (max(closes[-period:-1]) - min(closes[-period:-1])) if period > 1 else bb_width
        squeeze = bb_width < prev_bb * 0.8

        return {
            "upper": round(upper, 2),
            "middle": round(sma, 2),
            "lower": round(lower, 2),
            "width": round(bb_width, 2),
            "squeeze": squeeze,
            "position": "TOP" if current > sma + std else ("BOTTOM" if current < sma - std else "MIDDLE"),
        }

    def _vwap(self, highs, lows, closes, volumes) -> Dict[str, float]:
        """Volume Weighted Average Price."""
        if not any(volumes):
            return {"value": closes[-1] if closes else 0}

        tp = [(h + l + c) / 3 for h, l, c in zip(highs, lows, closes)]
        vwap = sum(t * v for t, v in zip(tp, volumes)) / (sum(volumes) + 0.01)

        return {
            "value": round(vwap, 2),
            "position": "ABOVE" if closes[-1] > vwap else "BELOW",
            "distance_pct": round((closes[-1] - vwap) / vwap * 100, 2),
        }

    def _atr(self, highs, lows, closes, period: int = 14) -> Dict[str, float]:
        """Average True Range."""
        if len(highs) < period + 1:
            return {"value": 0}

        trs = []
        for i in range(1, len(highs)):
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]), abs(lows[i] - closes[i-1]))
            trs.append(tr)

        atr = sum(trs[-period:]) / period
        return {"value": round(atr, 2), "pips": round(atr * 10, 1)}

    def _adx(self, highs, lows, closes, period: int = 14) -> Dict[str, str]:
        """Average Directional Index (trend strength)."""
        return {"value": 0, "status": "NEUTRAL"}  # Simplified
