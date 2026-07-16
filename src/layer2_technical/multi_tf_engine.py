"""
MULTI-TIMEFRAME ENGINE v2.
Menggabungkan semua analisis: SMC, Classical, SNR, Patterns, Candlesticks.
"""
import logging
from typing import List, Dict, Any, Optional
from .market_structure import MarketStructureEngine
from .smc_engine import SMCEngine
from .classical_indicators import ClassicalIndicators
from .market_profile import MarketProfile
from .snr_levels import SNRDetector
from .chart_patterns import ChartPatternDetector
from .candlestick_patterns import CandlestickPatternDetector

log = logging.getLogger("multi_tf")


class MultiTimeframeEngine:
    """Orchestrates all technical analysis across timeframes."""

    def __init__(self, config: dict):
        self.config = config
        self.timeframes = config.get("timeframes", ["M5", "M15", "H1", "H4", "D1"])
        self.structure = MarketStructureEngine(config)
        self.smc = SMCEngine(config)
        self.indicators = ClassicalIndicators(config)
        self.profile = MarketProfile(config)
        self.snr = SNRDetector(config)
        self.chart_patterns = ChartPatternDetector(config)
        self.candle_patterns = CandlestickPatternDetector(config)

    def analyze(self, data: Dict) -> Optional[Dict[str, Any]]:
        """Full technical analysis across all timeframes."""
        raw_candles = data.get("candles", [])
        if not raw_candles:
            log.error("No candles to analyze")
            return None

        primary_tf = data.get("timeframe", "M15")
        price = data.get("current_price", raw_candles[-1]["close"] if raw_candles else 0)

        tf_results = {}
        for tf in self.timeframes:
            candles = self._resample_candles(raw_candles, primary_tf, tf)
            if not candles:
                continue

            # Layer 2a: Structure + SMC
            structure = self.structure.analyze(candles, tf)
            smc = self.smc.analyze(candles, structure)

            # Layer 2b: Classical Indicators
            indicators = self.indicators.compute_all(candles)

            # Layer 2c: Market Profile (only for higher TFs)
            profile = self.profile.analyze(candles) if tf in ["H1", "H4", "D1"] else {}

            # Layer 2d: SNR — Support & Resistance (H1+)
            snr = self.snr.analyze(candles, tf) if tf in ["H1", "H4"] else {}

            # Layer 2e: Chart Patterns (H1+)
            chart_pats = self.chart_patterns.detect(candles) if tf in ["H1", "H4"] else []

            # Layer 2f: Candlestick Patterns
            candle_pats = self.candle_patterns.detect_all(candles) if tf in ["M15", "H1"] else {}

            tf_results[tf] = {
                "structure": structure,
                "smc": smc,
                "indicators": indicators,
                "market_profile": profile,
                "snr": snr,
                "chart_patterns": chart_pats,
                "candle_patterns": candle_pats,
                "candle_count": len(candles),
            }

        # Trend alignment across TFs
        trend_alignment = self._check_trend_alignment(tf_results)

        # Aggregate market regime
        regime = self._determine_regime(tf_results)

        return {
            "timeframes": tf_results,
            "current_price": price,
            "trend_alignment": trend_alignment,
            "dominant_trend": trend_alignment.get("dominant", "NEUTRAL"),
            "aligned_tfs": trend_alignment.get("bullish_tfs", []) + trend_alignment.get("bearish_tfs", []),
            "regime": regime,
            "source": data.get("_source", "unknown"),
        }

    def _resample_candles(self, candles: List[Dict], src_tf: str, target_tf: str) -> List[Dict]:
        if src_tf == target_tf or not candles:
            return candles
        tf_min = {"M5": 5, "M15": 15, "H1": 60, "H4": 240, "D1": 1440}
        src_m = tf_min.get(src_tf, 15)
        tgt_m = tf_min.get(target_tf, 60)
        gs = max(1, tgt_m // src_m)
        if gs <= 1:
            return candles
        resampled = []
        for i in range(0, len(candles), gs):
            g = candles[i:i + gs]
            if not g:
                continue
            resampled.append({
                "open": g[0]["open"], "high": max(c["high"] for c in g),
                "low": min(c["low"] for c in g), "close": g[-1]["close"],
                "volume": sum(c.get("volume", 0) for c in g),
            })
        return resampled

    def _check_trend_alignment(self, tf_results: Dict) -> Dict[str, Any]:
        bullish_tfs, bearish_tfs, neutral_tfs = [], [], []
        for tf, r in tf_results.items():
            d = r.get("structure", {}).get("direction", "NEUTRAL")
            if d == "BULLISH": bullish_tfs.append(tf)
            elif d == "BEARISH": bearish_tfs.append(tf)
            else: neutral_tfs.append(tf)

        dominant = "NEUTRAL"
        if "D1" in bullish_tfs or (len(bullish_tfs) > len(bearish_tfs) and "H4" in bullish_tfs):
            dominant = "BULLISH"
        elif "D1" in bearish_tfs or (len(bearish_tfs) > len(bullish_tfs) and "H4" in bearish_tfs):
            dominant = "BEARISH"
        elif len(bullish_tfs) > len(bearish_tfs):
            dominant = "BULLISH"
        elif len(bearish_tfs) > len(bullish_tfs):
            dominant = "BEARISH"

        diff = abs(len(bullish_tfs) - len(bearish_tfs))
        return {
            "dominant": dominant,
            "bullish_tfs": bullish_tfs, "bearish_tfs": bearish_tfs, "neutral_tfs": neutral_tfs,
            "alignment_quality": "STRONG" if diff >= 3 else ("MODERATE" if diff >= 1 else "WEAK"),
        }

    def _determine_regime(self, tf_results: Dict) -> str:
        h4 = tf_results.get("H4", {}).get("indicators", {})
        h1 = tf_results.get("H1", {}).get("indicators", {})
        adx = h4.get("adx", h1.get("adx", {}))
        bb = h1.get("bollinger", {})
        
        if adx.get("value", 0) >= 25:
            return "TRENDING" if adx.get("trend_strength") == "STRONG" else "NEUTRAL"
        if bb.get("squeeze"):
            return "RANGING"
        return "NEUTRAL"
