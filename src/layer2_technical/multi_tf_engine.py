"""
Multi-Timeframe Technical Engine.
Aggregates analysis across M5, M15, H1, H4, D1.
"""
import logging
from typing import List, Dict, Any, Optional
from .market_structure import MarketStructureEngine
from .smc_engine import SMCEngine
from .classical_indicators import ClassicalIndicators
from .market_profile import MarketProfile

log = logging.getLogger("multi_tf_engine")


class MultiTimeframeEngine:
    """Orchestrates multi-timeframe technical analysis."""

    def __init__(self, config: dict):
        self.config = config
        self.timeframes = config.get("timeframes", ["M5", "M15", "H1", "H4", "D1"])
        self.structure = MarketStructureEngine(config)
        self.smc = SMCEngine(config)
        self.indicators = ClassicalIndicators(config)
        self.profile = MarketProfile(config)

    def analyze(self, data: Dict) -> Optional[Dict[str, Any]]:
        """
        Run full technical analysis across all timeframes.
        
        Returns:
            dict with per-timeframe and aggregated results
        """
        raw_candles = data.get("candles", [])
        if not raw_candles:
            log.error("No candles to analyze")
            return None

        # In real implementation, we'd have separate candle data per TF.
        # For now, we analyze the highest TF available and derive others.
        tf_results = {}
        primary_tf = data.get("timeframe", "M15")
        price = data.get("current_price", raw_candles[-1]["close"] if raw_candles else 0)

        for tf in self.timeframes:
            candles = self._resample_candles(raw_candles, primary_tf, tf)
            if not candles:
                continue

            tf_results[tf] = {
                "structure": self.structure.analyze(candles, tf),
                "smc": self.smc.analyze(candles, {}),
                "indicators": self.indicators.compute_all(candles),
                "candle_count": len(candles),
            }

        # Determine primary trend alignment across TFs
        trend_alignment = self._check_trend_alignment(tf_results)

        return {
            "timeframes": tf_results,
            "current_price": price,
            "trend_alignment": trend_alignment,
            "dominant_trend": trend_alignment.get("dominant", "NEUTRAL"),
            "aligned_tfs": trend_alignment.get("bullish_tfs", []) + trend_alignment.get("bearish_tfs", []),
        }

    def _resample_candles(self, candles: List[Dict], src_tf: str, target_tf: str) -> List[Dict]:
        """Simple resampling of candle data to target timeframe."""
        # This is a simplified implementation
        # M5 → M15 = group 3, M5 → H1 = group 12, etc.
        if src_tf == target_tf or not candles:
            return candles

        tf_minutes = {"M5": 5, "M15": 15, "H1": 60, "H4": 240, "D1": 1440}
        src_min = tf_minutes.get(src_tf, 15)
        tgt_min = tf_minutes.get(target_tf, 60)

        group_size = max(1, tgt_min // src_min)
        if group_size <= 1:
            return candles

        resampled = []
        for i in range(0, len(candles), group_size):
            group = candles[i:i + group_size]
            if not group:
                continue
            resampled.append({
                "open": group[0]["open"],
                "high": max(c["high"] for c in group),
                "low": min(c["low"] for c in group),
                "close": group[-1]["close"],
                "volume": sum(c.get("volume", 0) for c in group),
                "timestamp": group[0].get("timestamp", ""),
            })

        return resampled

    def _check_trend_alignment(self, tf_results: Dict) -> Dict[str, Any]:
        """Check trend alignment across timeframes."""
        bullish_tfs = []
        bearish_tfs = []
        neutral_tfs = []

        for tf, result in tf_results.items():
            direction = result.get("structure", {}).get("direction", "NEUTRAL")
            if direction == "BULLISH":
                bullish_tfs.append(tf)
            elif direction == "BEARISH":
                bearish_tfs.append(tf)
            else:
                neutral_tfs.append(tf)

        # Dominant trend: higher TFs take precedence
        dominant = "NEUTRAL"
        if len(bullish_tfs) > len(bearish_tfs) and "H4" in bullish_tfs:
            dominant = "BULLISH"
        elif len(bearish_tfs) > len(bullish_tfs) and "H4" in bearish_tfs:
            dominant = "BEARISH"
        elif len(bullish_tfs) > len(bearish_tfs):
            dominant = "BULLISH"
        elif len(bearish_tfs) > len(bullish_tfs):
            dominant = "BEARISH"

        return {
            "dominant": dominant,
            "bullish_tfs": bullish_tfs,
            "bearish_tfs": bearish_tfs,
            "neutral_tfs": neutral_tfs,
            "alignment_quality": "STRONG" if abs(len(bullish_tfs) - len(bearish_tfs)) >= 2 else "MODERATE",
        }
