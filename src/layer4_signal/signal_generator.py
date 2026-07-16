"""
Layer 4 — Signal Generator
Menghasilkan sinyal dengan label kualitas:
- 🔥 EXCELLENT PROOF (score ≥ 85) → validasi dalam
- ✅ STANDARD (score 75-84) → validasi ringan
- ⏳ HOLD (score 60-74) → tunggu
- ❌ SKIP (< 60)
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .strategies import StrategySuite
from .confluence_engine import ConfluenceEngine

log = logging.getLogger("signal_generator")


class SignalGenerator:
    """Menghasilkan kandidat sinyal dengan grade kualitas."""

    EXCELLENT_THRESHOLD = 85
    STANDARD_THRESHOLD = 75
    HOLD_THRESHOLD = 60

    def __init__(self, config: dict):
        self.config = config
        self.strategies = StrategySuite(config)
        self.confluence = ConfluenceEngine(config)
        self.signal_seq = 0

    def generate(self, technical: Dict, fundamental: Dict) -> Optional[Dict[str, Any]]:
        """Generate sinyal candidate dengan grade."""
        self.signal_seq += 1

        # Step 1: Evaluate all 5 strategies
        strategy_results = self.strategies.evaluate_all(technical, fundamental)

        # Step 2: Calculate confluence
        confluence = self.confluence.calculate(strategy_results, fundamental)

        score = confluence.get("composite_score", 0)
        direction = confluence.get("direction", "NEUTRAL")

        # Step 3: Grade the signal
        if score >= self.EXCELLENT_THRESHOLD:
            grade = "EXCELLENT_PROOF"
            grade_label = "🔥 EXCELLENT PROOF"
        elif score >= self.STANDARD_THRESHOLD:
            grade = "STANDARD"
            grade_label = "✅ STANDARD"
        elif score >= self.HOLD_THRESHOLD:
            return {
                "signal_id": f"XAU-{datetime.now().strftime('%Y%m%d')}-{self.signal_seq:02d}",
                "grade": "HOLD",
                "composite_score": score,
                "direction": direction,
                "reason": f"Score {score} — hold for confirmation",
            }
        else:
            return {
                "grade": "SKIP",
                "composite_score": score,
                "direction": direction,
                "reason": f"Score {score} below threshold",
            }

        if not confluence.get("passes_threshold"):
            return {
                "grade": "SKIP",
                "composite_score": score,
                "direction": direction,
                "reason": confluence.get("reason", "Insufficient confluence"),
            }

        # Step 4: Entry point
        price = technical.get("current_price", 0)
        entry_info = self._find_entry(technical, direction)

        return {
            "signal_id": f"XAU-{datetime.now().strftime('%Y%m%d')}-{self.signal_seq:02d}",
            "timestamp": datetime.utcnow().isoformat(),
            "grade": grade,
            "grade_label": grade_label,
            "direction": f"{direction}_{entry_info['type']}",
            "entry_price": entry_info.get("price", price),
            "entry_type": entry_info.get("type", "LIMIT"),
            "composite_score": score,
            "confidence_bullish": confluence.get("bullish_confidence", 50),
            "confidence_bearish": confluence.get("bearish_confidence", 50),
            "active_strategies": confluence.get("active_strategies", []),
            "strategy_details": confluence.get("strategy_details", []),
            "direction_votes": confluence.get("direction_votes", {}),
            "analysis_summary": self._generate_summary(technical, direction, grade_label),
            "session": self._get_session(),
        }

    def _find_entry(self, technical: Dict, direction: str) -> Dict:
        price = technical.get("current_price", 0)
        tf_m15 = technical.get("timeframes", {}).get("M15", {})
        smc = tf_m15.get("smc", {})

        if direction == "BULLISH":
            obs = smc.get("order_blocks", [])
            bullish_obs = [ob for ob in obs if ob.get("type") == "BULLISH_OB" and not ob.get("mitigated")]
            if bullish_obs:
                ob = bullish_obs[-1]
                return {"price": round(ob.get("zone_low", price), 2), "type": "LIMIT", "limit": True}
            premium_discount = smc.get("premium_discount_zone", {})
            if premium_discount.get("zone") == "DISCOUNT":
                return {"price": round(premium_discount.get("midpoint", price), 2), "type": "LIMIT", "limit": True}
        else:
            obs = smc.get("order_blocks", [])
            bearish_obs = [ob for ob in obs if ob.get("type") == "BEARISH_OB" and not ob.get("mitigated")]
            if bearish_obs:
                ob = bearish_obs[-1]
                return {"price": round(ob.get("zone_high", price), 2), "type": "LIMIT", "limit": True}
            premium_discount = smc.get("premium_discount_zone", {})
            if premium_discount.get("zone") == "PREMIUM":
                return {"price": round(premium_discount.get("midpoint", price), 2), "type": "LIMIT", "limit": True}

        return {"price": round(price, 2), "type": "MARKET", "limit": False}

    def _get_session(self) -> str:
        hour = datetime.utcnow().hour
        if 12 <= hour < 14: return "LONDON_NY_OVERLAP"
        elif 7 <= hour < 10: return "LONDON_OPEN"
        elif 12 <= hour < 15: return "NY_OPEN"
        elif 0 <= hour < 7: return "ASIAN"
        elif 17 <= hour < 21: return "NY_CLOSE"
        else: return "NY_ACTIVE"

    def _generate_summary(self, technical: Dict, direction: str, grade: str) -> str:
        alignment = technical.get("trend_alignment", {})
        regime = technical.get("regime", "NEUTRAL")
        aligned = alignment.get("bullish_tfs" if "BULLISH" in direction else "bearish_tfs", [])
        return f"{grade} | {direction} | Aligned TFs: {', '.join(aligned) if aligned else 'N/A'} | Regime: {regime}"
