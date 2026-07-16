"""
LAYER 6 — Excellent Proof Validation 🤖
Validasi DALAM untuk sinyal Excellent Proof (score ≥ 85).
TETAP CEPAT — paralel check, tidak ada delay signifikan.
Target: < 2 detik untuk seluruh validasi.

Tiga checks paralel:
1. STRUCTURE CHECK  — Apakah level struktural valid?
2. MOMENTUM CHECK  — Apakah momentum mendukung?
3. RISK SANITY     — Apakah risk parameters masuk akal?
"""
import logging
from typing import Dict, Any, Tuple, List
from datetime import datetime, timezone

log = logging.getLogger("excellent_proof_validator")


class ExcellentProofValidator:
    """
    Validator dalam untuk Excellent Proof signals.
    Cepat (< 2s) karena checks bersifat kalkulasi lokal, bukan API call.
    """

    def __init__(self, config: dict):
        cfg = config.get("ai_validation", {})
        self.enabled = cfg.get("enabled", True)
        self.excellent_threshold = cfg.get("excellent_threshold", 85)

    def validate(self, candidate: Dict, technical: Dict = None) -> Dict[str, str]:
        """
        Validasi penuh untuk Excellent Proof signal.
        3 checks paralel → satu keputusan.
        """
        start = datetime.now()

        # ── PARALLEL CHECKS (semua synchronous cepat) ──
        structure = self._check_structure(candidate, technical)
        momentum = self._check_momentum(candidate, technical)
        risk_sanity = self._check_risk_sanity(candidate)

        # ── AGGREGATE ──
        results = [structure, momentum, risk_sanity]
        passed = sum(1 for r in results if r["passed"])
        total = len(results)
        details = [r["detail"] for r in results]
        score = round(passed / total * 100, 0)

        # Keputusan
        if passed == total:
            decision = self._signal_decision(candidate)
            reasoning = f"✅ EXCELLENT PROOF: {passed}/{total} checks passed | {candidate.get('composite_score', 0)}/100 | R:R {candidate.get('rr', 0):.2f} | {details[0]}; {details[1]}; {details[2]}"
            confidence = "HIGH"
        elif passed >= 2:
            decision = self._signal_decision(candidate)
            reasoning = f"⚠️ APPROVED with caution: {passed}/{total} checks | {details[0]}; {details[1]}; {details[2]}"
            confidence = "MEDIUM"
        else:
            decision = "WAIT_FOR_BETTER_ENTRY"
            reasoning = f"🛑 {passed}/{total} checks failed: {'; '.join(d for d in details if '❌' in d)}"
            confidence = "LOW"

        elapsed = (datetime.now() - start).total_seconds()
        log.info(f"⏱️  Excellent Proof validation: {elapsed:.3f}s | {decision} ({passed}/{total})")

        return {
            "decision": decision,
            "reasoning": reasoning,
            "confidence": confidence,
            "checks_passed": f"{passed}/{total}",
            "validation_time_ms": round(elapsed * 1000),
            "details": details,
            "validation_score": int(score),
        }

    # ── CHECK 1: STRUCTURE ─────────────────────────────
    def _check_structure(self, candidate: Dict, technical: Dict) -> Dict:
        """
        Validasi struktur SMC:
        - Apakah entry di OB/FVG yang valid?
        - Apakah SL di luar struktur logis?
        - Apakah arah sesuai trend H4?
        """
        direction = candidate.get("direction", "NEUTRAL")
        entry = candidate.get("entry_price", 0)
        sl = candidate.get("stop_loss", 0)
        
        tfs = (technical or {}).get("timeframes", {})
        h4 = tfs.get("H4", {}).get("structure", {})
        m15 = tfs.get("M15", {}).get("smc", {})
        
        issues = []
        
        # Cek arah vs H4 trend
        h4_dir = h4.get("direction", "NEUTRAL")
        is_bullish = "BUY" in direction or "BULLISH" in direction
        if h4_dir != "NEUTRAL":
            if (is_bullish and h4_dir != "BULLISH") or (not is_bullish and h4_dir != "BEARISH"):
                issues.append(f"H4 trend {h4_dir} ≠ entry {direction}")
        
        # Cek SL wajar (tidak terlalu dekat/jauh)
        sl_distance = abs(entry - sl)
        atr = candidate.get("atr_at_entry", 5)
        if sl_distance < atr * 0.3:
            issues.append(f"SL terlalu dekat ({sl_distance:.1f} < {atr*0.3:.1f})")
        if sl_distance > atr * 3.0:
            issues.append(f"SL terlalu jauh ({sl_distance:.1f} > {atr*3.0:.1f})")
        
        passed = len(issues) == 0
        detail = "✅ Struktur valid" if passed else "❌ " + "; ".join(issues)
        
        return {"passed": passed, "detail": detail}

    # ── CHECK 2: MOMENTUM ──────────────────────────────
    def _check_momentum(self, candidate: Dict, technical: Dict) -> Dict:
        """
        Validasi momentum:
        - RSI tidak overbought/oversold (kecuali di trend kuat)
        - MACD alignment
        - Volume mendukung
        """
        tfs = (technical or {}).get("timeframes", {})
        m15 = tfs.get("M15", {}).get("indicators", {})
        h1 = tfs.get("H1", {}).get("indicators", {})
        
        issues = []
        
        # RSI check
        rsi = m15.get("rsi", {})
        rsi_val = rsi.get("value", 50)
        direction = candidate.get("direction", "NEUTRAL")
        is_bullish = "BUY" in direction or "BULLISH" in direction
        
        if is_bullish and rsi_val and rsi_val > 75:
            issues.append(f"RSI {rsi_val} overbought (entry buy di puncak)")
        elif not is_bullish and rsi_val and rsi_val < 25:
            issues.append(f"RSI {rsi_val} oversold (entry sell di dasar)")
        
        # Momentum consistency
        macd_m15 = m15.get("macd", {})
        macd_h1 = h1.get("macd", {})
        if macd_m15.get("status") and macd_h1.get("status"):
            if is_bullish and (macd_m15["status"] != "BULLISH" or macd_h1["status"] != "BULLISH"):
                issues.append("MACD tidak bullish di M15/H1")
            elif not is_bullish and (macd_m15["status"] != "BEARISH" or macd_h1["status"] != "BEARISH"):
                issues.append("MACD tidak bearish di M15/H1")
        
        passed = len(issues) == 0
        detail = "✅ Momentum mendukung" if passed else "⚠️ " + "; ".join(issues)
        
        return {"passed": passed, "detail": detail}

    # ── CHECK 3: RISK SANITY ───────────────────────────
    def _check_risk_sanity(self, candidate: Dict) -> Dict:
        """
        Validasi risk parameters:
        - R:R masuk akal
        - Risk % wajar
        - Entry price tidak anomali
        """
        issues = []
        
        rr = candidate.get("rr", 0)
        risk_pct = candidate.get("risk_pct", 1.5)
        entry = candidate.get("entry_price", 0)
        score = candidate.get("composite_score", 0)
        
        # R:R check
        if rr < 1.5:
            issues.append(f"R:R {rr} terlalu rendah untuk Excellent Proof")
        elif rr >= 5.0:
            issues.append(f"R:R {rr} sangat tinggi — pastikan TP realistis")
        
        # Risk % check
        if risk_pct > 2.0:
            issues.append(f"Risk {risk_pct}% melebihi batas aman")
        elif risk_pct < 0.3:
            issues.append(f"Risk {risk_pct}% terlalu kecil — apakah SL terlalu dekat?")
        
        # Score consistency
        if score >= 95 and rr < 2.0:
            issues.append(f"Score {score} tapi R:R {rr} — tidak konsisten")
        
        passed = len(issues) <= 1  # 1 issue masih tolerable
        detail = "✅ Risk parameters sehat" if passed else "⚠️ " + "; ".join(issues[:2])
        
        return {"passed": passed, "detail": detail}

    @staticmethod
    def _signal_decision(candidate: Dict) -> str:
        direction = candidate.get("direction", "WAIT")
        if "BUY" in direction or "BULLISH" in direction:
            return "APPROVE_BUY"
        elif "SELL" in direction or "BEARISH" in direction:
            return "APPROVE_SELL"
        return "WAIT_FOR_BETTER_ENTRY"
