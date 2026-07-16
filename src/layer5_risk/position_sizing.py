"""
Position Sizing Adaptif — Fixed Fractional dengan dynamic adjustment.
Menyesuaikan ukuran posisi berdasarkan:
- Volatilitas pasar (ATR)
- Sesi perdagangan
- Kualitas sinyal (score)
- R:R yang ditawarkan
"""
import logging
from typing import Dict, Any, Optional

log = logging.getLogger("position_sizing")


class AdaptivePositionSizer:
    """Position sizer yang adaptif — ukuran berubah sesuai kondisi."""

    def __init__(self, config: dict):
        self.base_risk_pct = config.get("risk", {}).get("max_risk_pct", 1.5)

    def calculate(self, account_balance: float, entry: float, stop_loss: float,
                  signal_score: int = 75, regime: str = "NEUTRAL",
                  rr: float = 2.5, volatility: int = 3) -> Dict[str, Any]:
        """
        Hitung ukuran posisi dengan adaptive adjustment.
        
        Args:
            account_balance: Saldo akun (USD)
            entry: Harga entry
            stop_loss: Harga SL
            signal_score: Skor confluence (0-100)
            regime: market regime (TRENDING/RANGING/VOLATILE/NEUTRAL)
            rr: Risk:Reward ratio
            volatility: Tingkat volatilitas (1-5)
        """
        if stop_loss >= entry:
            return {"error": "SL tidak valid (di atas/bawah entry)"}

        risk_per_unit = abs(entry - stop_loss)
        if risk_per_unit <= 0:
            return {"error": "Risk per unit tidak valid"}

        # ── Dynamic risk multiplier ──
        risk_mult = 1.0

        # Bonus skor sinyal
        if signal_score >= 90:
            risk_mult += 0.15
        elif signal_score >= 80:
            risk_mult += 0.05

        # Penalti volatilitas tinggi
        if volatility >= 4:
            risk_mult -= 0.2
        elif volatility <= 2:
            risk_mult += 0.1

        # Bonus R:R superior
        if rr >= 4.0:
            risk_mult += 0.15
        elif rr >= 3.0:
            risk_mult += 0.1

        # Regime adjustment
        regime_adjust = {
            "TRENDING": 1.1,
            "RANGING": 0.8,
            "VOLATILE": 0.7,
            "NEUTRAL": 1.0,
        }
        risk_mult *= regime_adjust.get(regime, 1.0)

        # Final risk percentage (bounded 0.3% - 2.5%)
        final_risk_pct = max(0.3, min(2.5, self.base_risk_pct * risk_mult))
        total_risk_amount = account_balance * (final_risk_pct / 100)
        position_units = total_risk_amount / risk_per_unit

        return {
            "position_units": round(position_units, 4),
            "risk_amount": round(total_risk_amount, 2),
            "risk_pct": round(final_risk_pct, 2),
            "notional_value": round(position_units * entry, 2),
            "adjustment_factors": {
                "base_risk_pct": self.base_risk_pct,
                "score_bonus": f"+{risk_mult - 1.0:.0%}" if risk_mult > 1 else "",
                "volatility_penalty": f"-{0.2:.0%}" if volatility >= 4 else "",
                "rr_bonus": f"+{0.15:.0%}" if rr >= 4.0 else "",
                "regime_mult": regime_adjust.get(regime, 1.0),
            },
        }
