"""
Position Sizing Module: Fixed Fractional position sizing.
"""
import logging
from typing import Dict, Any, Optional

log = logging.getLogger("position_sizing")


class PositionSizer:
    """Calculates position size based on risk parameters."""

    def __init__(self, config: dict):
        cfg = config.get("risk", {})
        self.max_risk_pct = cfg.get("max_risk_pct", 1.5) / 100
        self.max_concurrent = cfg.get("max_concurrent", 3)

    def calculate(self, account_balance: float, entry: float, stop_loss: float) -> Dict[str, Any]:
        """Calculate position size using fixed fractional method."""
        if stop_loss >= entry:
            return {"error": "Invalid SL (above/below entry)"}

        risk_per_unit = abs(entry - stop_loss)
        if risk_per_unit <= 0:
            return {"error": "Invalid risk per unit"}

        total_risk_amount = account_balance * self.max_risk_pct
        position_units = total_risk_amount / risk_per_unit

        return {
            "position_units": round(position_units, 4),
            "risk_amount": round(total_risk_amount, 2),
            "risk_pct": self.max_risk_pct * 100,
            "notional_value": round(position_units * entry, 2),
            "leverage": 1,  # Spot trading
        }
