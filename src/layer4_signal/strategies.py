"""
STRATEGY SUITE v2 — 5 strategi + pemberat SNR/Patterns/Candles.
Setiap strategi menghasilkan score 0-100 dan direction.
SNR, Chart Patterns, Candlestick Patterns sebagai pemberat (bobot ±15%).
"""
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

log = logging.getLogger("strategies")


class StrategySuite:
    """5 strategies + pattern/snr/candle weights."""

    def __init__(self, config: dict):
        self.weights = config.get("strategy_weights", {
            "smc_structure": 30, "trend_following": 25, "mean_reversion": 15,
            "news_momentum": 20, "session_liquidity": 10,
        })

    def evaluate_all(self, technical: Dict, fundamental: Dict) -> Dict[str, Any]:
        """Evaluate all 5 strategies + apply pattern weights."""
        results = {
            "smc_structure": self._smc_strategy(technical),
            "trend_following": self._trend_strategy(technical),
            "mean_reversion": self._mean_reversion_strategy(technical),
            "news_momentum": self._news_strategy(fundamental),
            "session_liquidity": self._session_strategy(technical),
        }

        # ── APPLY PATTERN WEIGHTS ──
        # Pattern weights: tambah ±15% ke score & adjustment direction
        pattern_bias, pattern_weight = self._aggregate_patterns(technical)
        
        for name, result in results.items():
            if pattern_bias == result.get("direction", "NEUTRAL"):
                result["score"] = min(100, result["score"] + pattern_weight)
            elif pattern_bias != "NEUTRAL" and result.get("direction") != "NEUTRAL":
                result["score"] = max(0, result["score"] - pattern_weight // 2)
            
            if pattern_weight > 0:
                result["details_raw"] = result.get("details", "")
                if "patterns" not in result.get("details", ""):
                    result["details"] = (result.get("details", "") + 
                        f" | Patterns: {pattern_bias} ({pattern_weight:+d})")

        return results

    # ── AGGREGATE PATTERNS ──────────────────────────────
    def _aggregate_patterns(self, technical: Dict) -> Tuple[str, int]:
        """
        Aggregate semua pattern (chart + candle + SNR).
        Returns: (bias, weight) — weight 0-15, bias BULLISH/BEARISH/NEUTRAL
        """
        bullish_weight = 0
        bearish_weight = 0

        for tf_name, tf_data in technical.get("timeframes", {}).items():
            # Chart patterns
            for pat in tf_data.get("chart_patterns", []):
                if pat.get("direction") == "BULLISH":
                    bullish_weight += pat.get("confidence", 50) // 10
                elif pat.get("direction") == "BEARISH":
                    bearish_weight += pat.get("confidence", 50) // 10

            # Candlestick patterns
            candle = tf_data.get("candle_patterns", {})
            candle_score = candle.get("aggregate_score", 0)
            if candle_score > 0:
                bullish_weight += min(10, candle_score // 10)
            elif candle_score < 0:
                bearish_weight += min(10, abs(candle_score) // 10)

            # SNR — Support/Resistance proximity
            snr = tf_data.get("snr", {})
            nearest_support = snr.get("nearest_support")
            nearest_resistance = snr.get("nearest_resistance")
            current = snr.get("current_price", 0)
            
            if nearest_support and current > 0:
                dist_to_support = (current - nearest_support["price"]) / current * 100
                if dist_to_support < 0.3:  # dalam 0.3% dari support
                    bearish_weight += 3  # support bisa jebol
                elif dist_to_support < 0.1:  # sangat dekat
                    bullish_weight += 5  # support hold

            if nearest_resistance and current > 0:
                dist_to_resistance = (nearest_resistance["price"] - current) / current * 100
                if dist_to_resistance < 0.3:
                    bullish_weight += 3  # resistance bisa ditembus
                elif dist_to_resistance < 0.1:
                    bearish_weight += 5  # resistance hold

        if bullish_weight > bearish_weight:
            return "BULLISH", min(15, bullish_weight - bearish_weight)
        elif bearish_weight > bullish_weight:
            return "BEARISH", min(15, bearish_weight - bullish_weight)
        return "NEUTRAL", 0

    # ── STRATEGI 1: SMC STRUCTURE ───────────────────────
    def _smc_strategy(self, tech: Dict) -> Dict[str, Any]:
        score = 50
        direction = "NEUTRAL"
        details = []
        tfs = tech.get("timeframes", {})

        for tf_check in ["H4", "H1", "M15"]:
            tf = tfs.get(tf_check, {})
            struct = tf.get("structure", {})
            smc = tf.get("smc", {})
            summary = smc.get("summary", {})

            # Structure direction
            s_dir = struct.get("direction", "NEUTRAL")
            if s_dir == "BULLISH":
                score += 10 if tf_check == "H4" else 5
                if direction == "NEUTRAL": direction = "BULLISH"
            elif s_dir == "BEARISH":
                score += 10 if tf_check == "H4" else 5
                if direction == "NEUTRAL": direction = "BEARISH"

            # CHOCH bonus
            for choch in struct.get("choch", []):
                if "BULLISH" in choch.get("type", ""):
                    score += 8; direction = "BULLISH"; details.append(f"{tf_check} Bullish CHOCH")
                elif "BEARISH" in choch.get("type", ""):
                    score += 8; direction = "BEARISH"; details.append(f"{tf_check} Bearish CHOCH")

            # Fresh OB
            for ob in smc.get("order_blocks", [])[:2]:
                if ob.get("fresh") and abs(ob.get("distance_pct", 99)) < 0.5:
                    score += 5
                    details.append(f"{tf_check} Fresh {ob['type']}")

            # FVG
            for fvg in smc.get("fair_value_gaps", [])[:1]:
                if fvg.get("fresh"):
                    score += 3; details.append(f"{tf_check} FVG {fvg['size_pips']:.1f}p")

            # SMC summary bias
            smc_bias = summary.get("bias", "NEUTRAL")
            if smc_bias == direction:
                score += 5

        # Direction consistency
        if direction != "NEUTRAL" and not details:
            details.append(f"SMC {direction}")

        return {"score": min(100, score), "direction": direction, 
                "details": "; ".join(details) if details else "No clear SMC"}

    # ── STRATEGI 2: TREND FOLLOWING ────────────────────
    def _trend_strategy(self, tech: Dict) -> Dict[str, Any]:
        score = 50
        direction = "NEUTRAL"
        details = []
        tfs = tech.get("timeframes", {})

        # EMA alignment across TFs
        ema_aligned = {"BULLISH": 0, "BEARISH": 0}
        for tf_check in ["M15", "H1", "H4"]:
            tf = tfs.get(tf_check, {})
            ind = tf.get("indicators", {})
            ema = ind.get("ema", {})
            if ema.get("trend") == "BULLISH":
                ema_aligned["BULLISH"] += 1
                score += 8
            elif ema.get("trend") == "BEARISH":
                ema_aligned["BEARISH"] += 1
                score += 8

        if ema_aligned["BULLISH"] > ema_aligned["BEARISH"] and ema_aligned["BULLISH"] >= 2:
            direction = "BULLISH"
        elif ema_aligned["BEARISH"] > ema_aligned["BULLISH"] and ema_aligned["BEARISH"] >= 2:
            direction = "BEARISH"

        # ADX confirmation
        for tf in ["H1", "H4"]:
            adx = tfs.get(tf, {}).get("indicators", {}).get("adx", {})
            if adx.get("trend_strength") == "STRONG" and adx.get("di_bias") == direction:
                score += 10
                details.append(f"{tf} ADX {adx.get('value', 0):.0f} ({adx.get('di_bias')})")
            elif adx.get("trend_strength") == "STRONG" and direction == "NEUTRAL":
                direction = adx.get("di_bias", "NEUTRAL")
                score += 5

        # RSI in trend
        for tf in ["H1", "M15"]:
            rsi = tfs.get(tf, {}).get("indicators", {}).get("rsi", {})
            rsi_val = rsi.get("value", 50)
            if 40 <= rsi_val <= 60 and direction != "NEUTRAL":
                score += 5
                details.append(f"{tf} RSI pullback {rsi_val:.0f}")

        return {"score": min(100, score), "direction": direction,
                "details": "; ".join(details) if details else "Trend not aligned"}

    # ── STRATEGI 3: MEAN REVERSION ─────────────────────
    def _mean_reversion_strategy(self, tech: Dict) -> Dict[str, Any]:
        score = 30
        direction = "NEUTRAL"
        details = []
        m15 = tech.get("timeframes", {}).get("M15", {}).get("indicators", {})

        rsi = m15.get("rsi", {})
        bb = m15.get("bollinger", {})
        stoch = m15.get("stochastic", {})
        vwap = m15.get("vwap", {})

        # RSI extremes
        if rsi.get("oversold"):
            score += 25; direction = "BULLISH"; details.append("RSI oversold")
        elif rsi.get("overbought"):
            score += 25; direction = "BEARISH"; details.append("RSI overbought")

        # Bollinger extremes
        if bb.get("position") == "BOTTOM" and direction == "NEUTRAL":
            score += 15; direction = "BULLISH"; details.append("BB lower band touch")
        elif bb.get("position") == "TOP" and direction == "NEUTRAL":
            score += 15; direction = "BEARISH"; details.append("BB upper band touch")

        # BB squeeze (breakout imminent)
        if bb.get("squeeze"):
            score += 10; details.append("BB squeeze")

        # Stochastic
        if stoch.get("status") == "OVERSOLD" and direction == "BULLISH":
            score += 10
        elif stoch.get("status") == "OVERBOUGHT" and direction == "BEARISH":
            score += 10

        # VWAP deviation
        dist = abs(vwap.get("distance_pct", 0))
        if dist > 0.5:
            bonus = min(10, int(dist * 5))
            score += bonus
            details.append(f"VWAP dev {dist:.2f}%")

        return {"score": min(100, score), "direction": direction,
                "details": "; ".join(details) if details else "No reversion setup"}

    # ── STRATEGI 4: NEWS MOMENTUM ──────────────────────
    def _news_strategy(self, fundamental: Dict) -> Dict[str, Any]:
        score = 50
        direction = "NEUTRAL"
        details = []

        impact = fundamental.get("impact_score", {})
        sentiment = fundamental.get("news_sentiment", {})

        if impact.get("bias") == "BULLISH":
            score += 20; direction = "BULLISH"
            details.append(f"Fundamental bullish ({impact.get('score', 0)}/100)")
        elif impact.get("bias") == "BEARISH":
            score += 20; direction = "BEARISH"
            details.append(f"Fundamental bearish ({impact.get('score', 0)}/100)")

        news_sent = sentiment.get("overall_sentiment", 0)
        if news_sent > 0.3:
            score += 10; details.append("News sentiment bullish")
        elif news_sent < -0.3:
            score += 10; details.append("News sentiment bearish")

        next_ev = fundamental.get("next_high_impact")
        if next_ev:
            score += 5
            details.append(f"⚠️ {next_ev.get('event', '')} upcoming")

        return {"score": min(100, score), "direction": direction,
                "details": "; ".join(details) if details else "No news catalyst"}

    # ── STRATEGI 5: SESSION LIQUIDITY ──────────────────
    def _session_strategy(self, tech: Dict) -> Dict[str, Any]:
        score = 40
        direction = "NEUTRAL"
        details = []
        now = datetime.utcnow()
        hour = now.hour

        # Session probability
        if 12 <= hour < 14:  # London/NY overlap
            score += 20; details.append("LONDON+NY overlap — highest probability")
        elif 7 <= hour < 10:  # London open
            score += 15; details.append("London Open — momentum entries")
        elif 12 <= hour < 15:  # NY open
            score += 15; details.append("NY Open — high volatility")
        elif 0 <= hour < 7:  # Asian
            score += 5; details.append("Asian session — range tradings")

        # Liquidity sweeps
        for tf_name in ["M15", "H1"]:
            smc = tech.get("timeframes", {}).get(tf_name, {}).get("smc", {})
            liq = smc.get("liquidity_pools", {})
            buy_side = liq.get("nearest_buy_side")
            sell_side = liq.get("nearest_sell_side")
            current = tech.get("current_price", 0)

            if buy_side and current > 0:
                dist_above = (buy_side - current) / current * 100
                if dist_above < 0.3:
                    score += 8; direction = "BULLISH"
                    details.append(f"{tf_name} Buy-side liquidity sweep possible")

            if sell_side and current > 0:
                dist_below = (current - sell_side) / current * 100
                if dist_below < 0.3:
                    score += 8; direction = "BEARISH"
                    details.append(f"{tf_name} Sell-side liquidity sweep possible")

        return {"score": min(100, score), "direction": direction,
                "details": "; ".join(details) if details else "No session setup"}
