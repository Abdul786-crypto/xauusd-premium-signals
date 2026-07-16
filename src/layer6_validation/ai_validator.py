"""
AI Validation Layer: Human-AI loop validation.
Generates structured prompt for AI review before signal dispatch.
"""
import logging
from typing import Dict, Any
from datetime import datetime

log = logging.getLogger("ai_validator")


class AIValidator:
    """Generates AI validation prompts and processes decisions."""

    def __init__(self, config: dict):
        cfg = config.get("ai_validation", {})
        self.enabled = cfg.get("enabled", True)
        self.threshold = cfg.get("threshold", 75)
        self.require_approval = cfg.get("require_human_approval", True)

    def validate(self, candidate: Dict) -> Dict[str, str]:
        """
        Generate validation prompt and return decision.
        In production, this sends to AI for review.
        In auto-mode, applies rule-based validation.
        """
        prompt = self._build_prompt(candidate)
        decision, reasoning = self._auto_validate(candidate)

        log.info(f"🤖 AI Validation: {decision}")
        log.debug(f"Prompt:\n{prompt}")

        return {
            "decision": decision,
            "reasoning": reasoning,
            "prompt": prompt,
            "requires_human": self.require_approval and decision.startswith("APPROVE"),
        }

    def _build_prompt(self, candidate: Dict) -> str:
        """Build the structured AI validation prompt."""
        direction = candidate.get("direction", "WAIT")
        entry = candidate.get("entry_price", 0)
        sl = candidate.get("stop_loss", 0)
        tp = candidate.get("take_profit", 0)
        rr = candidate.get("rr", 0)
        score = candidate.get("composite_score", 0)
        strategies = candidate.get("strategy_details", [])
        votes = candidate.get("direction_votes", {})
        analysis = candidate.get("analysis_summary", "")

        prompt = f"""
SIGNAL CANDIDATE FOR XAUUSD
===========================
Time: {candidate.get('timestamp', datetime.utcnow().isoformat())} UTC
Direction: {direction}
Entry: {entry} ({candidate.get('entry_type', 'LIMIT')})
SL: {sl} | TP: {tp} | R:R {rr:.2f}

TECHNICAL CONFLUENCE:
{chr(10).join('- ' + s for s in strategies)}
COMPOSITE SCORE: {score}/100
Direction Votes: {votes}

ANALYSIS: {analysis}

DECISION: [APPROVE_BUY / APPROVE_SELL / REJECT / WAIT_FOR_BETTER_ENTRY / REDUCE_RISK]
REASONING: 
"""
        return prompt

    def _auto_validate(self, candidate: Dict) -> tuple:
        """Rule-based auto-validation when AI is not available."""
        score = candidate.get("composite_score", 0)
        rr = candidate.get("rr", 0)
        direction = candidate.get("direction", "WAIT")

        if score >= 85 and rr >= 2.5:
            if "BUY" in direction or "BULLISH" in direction:
                return "APPROVE_BUY", f"High confluence ({score}/100) with strong R:R ({rr:.2f})"
            else:
                return "APPROVE_SELL", f"High confluence ({score}/100) with strong R:R ({rr:.2f})"

        elif score >= 75 and rr >= 2.0:
            if "BUY" in direction or "BULLISH" in direction:
                return "APPROVE_BUY", f"Good setup ({score}/100), monitor entry closely"
            else:
                return "APPROVE_SELL", f"Good setup ({score}/100), monitor entry closely"

        elif score >= 60:
            return "WAIT_FOR_BETTER_ENTRY", f"Score {score} borderline — wait for confirmation"

        else:
            return "REJECT", f"Score {score} below threshold, insufficient confluence"
