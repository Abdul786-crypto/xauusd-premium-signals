"""
Confluence Engine: Aggregates strategies into composite score.
Minimum 3/5 strategies aligned, min score 75/100.
"""
import logging
from typing import Dict, Any, List

log = logging.getLogger("confluence_engine")


class ConfluenceEngine:
    """Aggregates multiple strategy scores into composite signal."""

    def __init__(self, config: dict):
        cfg = config.get("confluence", {})
        self.min_score = cfg.get("min_score", 75)
        self.min_agreement = cfg.get("min_direction_agreement", 4)
        self.min_active = cfg.get("min_active_strategies", 3)
        self.news_bonus = cfg.get("news_alignment_bonus", 10)

    def calculate(self, strategies: Dict[str, Any], fundamental: Dict) -> Dict[str, Any]:
        """Calculate composite confluence score and direction."""
        # Track direction votes
        direction_votes = {"BULLISH": 0, "BEARISH": 0, "NEUTRAL": 0}
        weighted_scores = {"BULLISH": 0.0, "BEARISH": 0.0}
        active_strategies = []
        details = []

        strategy_weights = {
            "smc_structure": 30,
            "trend_following": 25,
            "mean_reversion": 15,
            "news_momentum": 20,
            "session_liquidity": 10,
        }

        for name, result in strategies.items():
            score = result.get("score", 0)
            direction = result.get("direction", "NEUTRAL")
            weight = strategy_weights.get(name, 10)

            if score >= 50:  # Active strategy
                active_strategies.append(name)
                direction_votes[direction] += 1

                if direction != "NEUTRAL":
                    weighted_scores[direction] += score * weight / 100

                details.append(f"{name}: {score}/100 ({direction})")

        # Determine direction by weighted score and vote count
        total_weighted = sum(weighted_scores.values())
        if total_weighted > 0:
            bullish_pct = weighted_scores.get("BULLISH", 0) / total_weighted
            bearish_pct = weighted_scores.get("BEARISH", 0) / total_weighted
        else:
            bullish_pct = bearish_pct = 0.5

        # Direction agreement check
        if direction_votes["BULLISH"] >= self.min_agreement:
            final_direction = "BULLISH"
        elif direction_votes["BEARISH"] >= self.min_agreement:
            final_direction = "BEARISH"
        elif bullish_pct > bearish_pct and direction_votes["BULLISH"] >= self.min_active:
            final_direction = "BULLISH"
        elif bearish_pct > bullish_pct and direction_votes["BEARISH"] >= self.min_active:
            final_direction = "BEARISH"
        else:
            final_direction = "NEUTRAL"

        # Composite score
        composite = max(weighted_scores.values()) if final_direction != "NEUTRAL" else 0

        # News alignment bonus
        news_bias = fundamental.get("impact_score", {}).get("bias", "NEUTRAL")
        if news_bias == final_direction:
            composite += self.news_bonus
            details.append(f"News bonus: +{self.news_bonus}")

        composite = min(100, int(composite))

        return {
            "composite_score": composite,
            "direction": final_direction,
            "direction_votes": direction_votes,
            "active_strategies": active_strategies,
            "strategy_details": details,
            "passes_threshold": composite >= self.min_score and final_direction != "NEUTRAL",
            "bullish_confidence": round(bullish_pct * 100, 1),
            "bearish_confidence": round(bearish_pct * 100, 1),
        }
