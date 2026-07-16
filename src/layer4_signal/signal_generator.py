"""
Signal Generator: Combines all analysis into a final signal candidate.
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .strategies import StrategySuite
from .confluence_engine import ConfluenceEngine

log = logging.getLogger("signal_generator")


class SignalGenerator:
    """Generates final signal candidates from technical + fundamental analysis."""

    def __init__(self, config: dict):
        self.config = config
        self.strategies = StrategySuite(config)
        self.confluence = ConfluenceEngine(config)
        self.signal_seq = 0

    def generate(self, technical: Dict, fundamental: Dict) -> Optional[Dict[str, Any]]:
        """Generate a signal candidate from all analysis data."""
        self.signal_seq += 1

        # Step 1: Evaluate all strategies
        strategy_results = self.strategies.evaluate_all(technical, fundamental)

        # Step 2: Calculate confluence
        confluence = self.confluence.calculate(strategy_results, fundamental)

        if not confluence.get("passes_threshold"):
            return {
                "composite_score": confluence.get("composite_score", 0),
                "direction": confluence.get("direction", "NEUTRAL"),
                "reason": "Below threshold",
                "details": confluence.get("strategy_details", []),
            }

        # Step 3: Determine entry type
        direction = confluence["direction"]
        price = technical.get("current_price", 0)

        # Find entry level from technical data
        entry_info = self._find_entry(technical, direction)

        return {
            "signal_id": f"XAU-{datetime.now().strftime('%Y%m%d')}-{self.signal_seq:02d}",
            "timestamp": datetime.utcnow().isoformat(),
            "direction": f"{direction}_LIMIT" if entry_info.get("limit") else direction,
            "entry_price": entry_info.get("price", price),
            "entry_type": entry_info.get("type", "LIMIT"),
            "composite_score": confluence.get("composite_score", 0),
            "confidence_bullish": confluence.get("bullish_confidence", 50),
            "confidence_bearish": confluence.get("bearish_confidence", 50),
            "active_strategies": confluence.get("active_strategies", []),
            "strategy_details": confluence.get("strategy_details", []),
            "direction_votes": confluence.get("direction_votes", {}),
            "analysis_summary": self._generate_summary(technical, direction),
            "session": self._get_session(),
        }

    def _find_entry(self, technical: Dict, direction: str) -> Dict:
        """Find optimal entry price and type."""
        price = technical.get("current_price", 0)
        tf_m15 = technical.get("timeframes", {}).get("M15", {})
        smc = tf_m15.get("smc", {})

        # Try to find entry at Order Block
        if direction == "BULLISH":
            obs = smc.get("order_blocks", [])
            bullish_obs = [ob for ob in obs if ob.get("type") == "BULLISH_OB" and not ob.get("mitigated")]
            if bullish_obs:
                ob = bullish_obs[-1]
                return {"price": round(ob.get("zone_low", price), 2), "type": "LIMIT", "limit": True}

            # Fall back to discount zone
            premium_discount = smc.get("premium_discount_zone", {})
            if premium_discount.get("zone") == "DISCOUNT":
                return {"price": round(premium_discount.get("midpoint", price), 2), "type": "LIMIT", "limit": True}

        elif direction == "BEARISH":
            obs = smc.get("order_blocks", [])
            bearish_obs = [ob for ob in obs if ob.get("type") == "BEARISH_OB" and not ob.get("mitigated")]
            if bearish_obs:
                ob = bearish_obs[-1]
                return {"price": round(ob.get("zone_high", price), 2), "type": "LIMIT", "limit": True}

            premium_discount = smc.get("premium_discount_zone", {})
            if premium_discount.get("zone") == "PREMIUM":
                return {"price": round(premium_discount.get("midpoint", price), 2), "type": "LIMIT", "limit": True}

        # Market order fallback
        return {"price": round(price, 2), "type": "MARKET", "limit": False}

    def _get_session(self) -> str:
        """Determine current trading session."""
        hour = datetime.utcnow().hour
        if 7 <= hour < 10:
            return "LONDON_OPEN"
        elif 12 <= hour < 15:
            return "NY_OPEN"
        elif 23 <= hour or hour < 2:
            return "ASIAN"
        elif 2 <= hour < 7:
            return "ASIAN_LATE"
        else:
            return "NY_ACTIVE"

    def _generate_summary(self, technical: Dict, direction: str) -> str:
        """Generate human-readable summary."""
        trend = technical.get("dominant_trend", "NEUTRAL")
        alignment = technical.get("trend_alignment", {})
        aligned = alignment.get("bullish_tfs" if direction == "BULLISH" else "bearish_tfs", [])
        return f"{direction} with {trend} dominant trend. Aligned TFs: {', '.join(aligned) if aligned else 'N/A'}"
