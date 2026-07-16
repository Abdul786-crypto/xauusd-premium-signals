"""
Five Strategy Suite for signal generation:
1. SMC Structure (30%)
2. Trend Following (25%)
3. Mean Reversion (15%)
4. News Momentum (20%)
5. Session Liquidity (10%)
"""
import logging
from typing import Dict, Any, Optional

log = logging.getLogger("strategies")


class StrategySuite:
    """Implements all 5 trading strategies."""

    def __init__(self, config: dict):
        self.weights = config.get("strategy_weights", {
            "smc_structure": 30,
            "trend_following": 25,
            "mean_reversion": 15,
            "news_momentum": 20,
            "session_liquidity": 10,
        })

    def evaluate_all(self, technical: Dict, fundamental: Dict) -> Dict[str, Any]:
        """Evaluate all strategies and return scores."""
        return {
            "smc_structure": self._smc_structure(technical),
            "trend_following": self._trend_following(technical),
            "mean_reversion": self._mean_reversion(technical),
            "news_momentum": self._news_momentum(fundamental),
            "session_liquidity": self._session_liquidity(technical),
        }

    def _smc_structure(self, tech: Dict) -> Dict[str, Any]:
        """SMC Strategy: BOS/CHOCH alignment + OB/FVG quality."""
        score = 50
        direction = "NEUTRAL"
        details = []

        alignment = tech.get("trend_alignment", {})
        tfs = tech.get("timeframes", {})

        # Check H4 structure
        h4 = tfs.get("H4", {}).get("structure", {})
        h1 = tfs.get("H1", {}).get("structure", {})

        if h4.get("direction") == "BULLISH":
            score += 15
            direction = "BULLISH"
            details.append("H4 BULLISH")
        elif h4.get("direction") == "BEARISH":
            score += 15
            direction = "BEARISH"
            details.append("H4 BEARISH")

        # CHOCH bonus
        choch_h4 = h4.get("choch", [])
        if choch_h4:
            score += 10
            details.append(f"{choch_h4[0]['type']} detected")

        # Check M15 entry trigger
        m15_smc = tfs.get("M15", {}).get("smc", {})
        obs = m15_smc.get("order_blocks", [])
        if obs:
            freshest = obs[-1]
            if not freshest.get("mitigated"):
                score += 10
                details.append(f"Fresh OB: {freshest['type']}")

        fvgs = m15_smc.get("fair_value_gaps", [])
        if fvgs and not fvgs[-1].get("filled"):
            score += 5
            details.append("FVG unfilled")

        return {
            "score": min(100, score),
            "direction": direction,
            "details": "; ".join(details) if details else "No clear SMC signal",
        }

    def _trend_following(self, tech: Dict) -> Dict[str, Any]:
        """Trend Following: EMA alignment + RSI pullback."""
        score = 50
        direction = "NEUTRAL"
        details = []

        for tf_name in ["H4", "H1", "M15"]:
            tf_data = tech.get("timeframes", {}).get(tf_name, {})
            indicators = tf_data.get("indicators", {})
            ema = indicators.get("ema", {})

            if ema.get("trend") == "BULLISH":
                score += 8
                direction = "BULLISH" if direction == "NEUTRAL" else direction
                if direction != "BULLISH":
                    direction = "NEUTRAL"
            elif ema.get("trend") == "BEARISH":
                score += 8
                direction = "BEARISH" if direction == "NEUTRAL" else direction
                if direction != "BEARISH":
                    direction = "NEUTRAL"

            # RSI pullback in trend
            rsi = indicators.get("rsi", {})
            if rsi.get("value", 50) and 40 <= rsi.get("value", 50) <= 60:
                score += 5
                details.append(f"RSI pullback {tf_name}")

        return {
            "score": min(100, score),
            "direction": direction,
            "details": "; ".join(details) if details else "Trend not aligned",
        }

    def _mean_reversion(self, tech: Dict) -> Dict[str, Any]:
        """Mean Reversion: RSI extremes + BB squeeze + VWAP deviation."""
        score = 30  # lower baseline
        direction = "NEUTRAL"
        details = []

        m15 = tech.get("timeframes", {}).get("M15", {})
        indicators = m15.get("indicators", {})
        rsi = indicators.get("rsi", {})
        bb = indicators.get("bollinger", {})
        vwap = indicators.get("vwap", {})

        # RSI extreme
        if rsi.get("oversold"):
            score += 25
            direction = "BULLISH"
            details.append("RSI oversold")
        elif rsi.get("overbought"):
            score += 25
            direction = "BEARISH"
            details.append("RSI overbought")

        # BB squeeze
        if bb.get("squeeze"):
            score += 10
            details.append("BB squeeze")

        # VWAP deviation
        if vwap.get("distance_pct", 0) and abs(vwap.get("distance_pct", 0)) > 0.5:
            score += 10
            direction = "BULLISH" if vwap.get("position") == "BELOW" else "BEARISH"
            details.append(f"VWAP deviation {vwap.get('distance_pct', 0):.1f}%")

        return {
            "score": min(100, score),
            "direction": direction,
            "details": "; ".join(details) if details else "No reversion setup",
        }

    def _news_momentum(self, fundamental: Dict) -> Dict[str, Any]:
        """News Momentum: Surprise index + sentiment."""
        score = 50
        direction = "NEUTRAL"
        details = []

        impact = fundamental.get("impact_score", {})
        sentiment = fundamental.get("news_sentiment", {})

        if impact.get("bias") == "BULLISH":
            score += 20
            direction = "BULLISH"
            details.append("Fundamental bullish")
        elif impact.get("bias") == "BEARISH":
            score += 20
            direction = "BEARISH"
            details.append("Fundamental bearish")

        if sentiment.get("overall_sentiment", 0) > 0.3:
            score += 10
            details.append("Bullish news flow")
        elif sentiment.get("overall_sentiment", 0) < -0.3:
            score += 10
            details.append("Bearish news flow")

        next_event = fundamental.get("next_high_impact")
        if next_event:
            score += 5
            details.append(f"Upcoming: {next_event.get('event', '')}")

        return {
            "score": min(100, score),
            "direction": direction,
            "details": "; ".join(details) if details else "No news catalyst",
        }

    def _session_liquidity(self, tech: Dict) -> Dict[str, Any]:
        """Session Liquidity: Killzone sweeps + reversals."""
        score = 40
        direction = "NEUTRAL"
        details = []

        now = datetime.utcnow()
        hour = now.hour

        # London Open (07:00-10:00 UTC)
        if 7 <= hour < 10:
            score += 15
            details.append("London Open session")
        # NY Open (12:00-15:00 UTC)
        elif 12 <= hour < 15:
            score += 15
            details.append("NY Open session")
        # Asian overlap
        elif 23 <= hour or hour < 2:
            score += 5
            details.append("Asian session")

        # Check for liquidity sweeps (simplified)
        m15 = tech.get("timeframes", {}).get("M15", {}).get("smc", {})
        liq = m15.get("liquidity_pools", {})
        if liq.get("buy_side_liquidity") or liq.get("sell_side_liquidity"):
            score += 10
            if liq.get("buy_side_liquidity"):
                direction = "BULLISH"
                details.append("Buy-side liquidity sweep possible")
            else:
                direction = "BEARISH"
                details.append("Sell-side liquidity sweep possible")

        return {
            "score": min(100, score),
            "direction": direction,
            "details": "; ".join(details) if details else "No session setup",
        }


from datetime import datetime
