"""
LAYER 5 — Adaptive Risk Engine 🔒
Risk yang pintar — menyesuaikan diri dengan kondisi pasar XAUUSD:
- Market regime (trending/ranging/volatile)
- Session (London/NY/Asian)
- ATR dinamis
- News proximity
- R:R superior sesuai konteks
"""
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timezone

log = logging.getLogger("risk_engine")


class MarketRegime:
    """Deteksi kondisi pasar XAUUSD saat ini."""
    
    @staticmethod
    def detect(technical: Dict) -> Dict[str, Any]:
        """
        Deteksi regime pasar berdasarkan data teknikal.
        Returns: regime, volatility, liquidity, confidence
        """
        tfs = technical.get("timeframes", {})
        h1 = tfs.get("H1", {}).get("indicators", {})
        m15 = tfs.get("M15", {}).get("indicators", {})
        
        # ATR untuk volatility
        atr_h1 = h1.get("atr", {}).get("value", 5)
        atr_m15 = m15.get("atr", {}).get("value", 3)
        avg_atr = (atr_h1 + atr_m15) / 2
        
        # ADX untuk trending vs ranging (simulasi dari indikator yg ada)
        trend_alignment = technical.get("trend_alignment", {})
        alignment_quality = trend_alignment.get("alignment_quality", "MODERATE")
        dominant_trend = trend_alignment.get("dominant", "NEUTRAL")
        
        # Bollinger squeeze detection
        bb = m15.get("bollinger", {})
        bb_squeeze = bb.get("squeeze", False)
        
        # Regime determination
        if bb_squeeze and dominant_trend == "NEUTRAL":
            regime = "RANGING"
            regime_desc = "Market dalam fase konsolidasi — antisipasi breakout"
        elif alignment_quality == "STRONG" and dominant_trend != "NEUTRAL":
            regime = "TRENDING"
            regime_desc = f"Trend {dominant_trend} kuat — konfirmasi multi-TF"
        elif avg_atr > 8:  # ATR besar untuk XAUUSD
            regime = "VOLATILE"
            regime_desc = "Volatilitas tinggi — SL perlu lebih lebar"
        else:
            regime = "NEUTRAL"
            regime_desc = "Pasar normal — ikuti struktur"
        
        # Volatility level (1-5)
        vol_level = 3
        if avg_atr > 10: vol_level = 5
        elif avg_atr > 8: vol_level = 4
        elif avg_atr > 5: vol_level = 3
        elif avg_atr > 3: vol_level = 2
        else: vol_level = 1
        
        return {
            "regime": regime,
            "description": regime_desc,
            "volatility_level": vol_level,
            "atr_average": round(avg_atr, 2),
            "dominant_trend": dominant_trend,
            "bb_squeeze": bb_squeeze,
            "alignment_quality": alignment_quality,
        }


class SessionAnalyzer:
    """Analisis sesi perdagangan untuk penyesuaian risiko."""
    
    SESSIONS = {
        "ASIAN": {"hours": (0, 8), "spread_mult": 1.3, "risk_mult": 0.8},
        "LONDON_OPEN": {"hours": (7, 10), "spread_mult": 1.0, "risk_mult": 1.1},
        "LONDON_ACTIVE": {"hours": (10, 12), "spread_mult": 1.0, "risk_mult": 1.0},
        "NY_OPEN": {"hours": (12, 15), "spread_mult": 0.9, "risk_mult": 1.15},
        "NY_ACTIVE": {"hours": (15, 17), "spread_mult": 1.0, "risk_mult": 1.0},
        "NY_CLOSE": {"hours": (17, 21), "spread_mult": 1.1, "risk_mult": 0.9},
        "OVERLAP": {"hours": (12, 14), "spread_mult": 0.8, "risk_mult": 1.2},
    }
    
    @classmethod
    def analyze(cls) -> Dict[str, Any]:
        """Analisis sesi saat ini."""
        now = datetime.now(timezone.utc)
        hour = now.hour + now.minute / 60
        
        # Deteksi overlap London + NY (12:00-14:00 UTC)
        if 12 <= hour < 14:
            session = "OVERLAP"
        elif 7 <= hour < 10:
            session = "LONDON_OPEN"
        elif 10 <= hour < 12:
            session = "LONDON_ACTIVE"
        elif 12 <= hour < 15:
            session = "NY_OPEN"
        elif 15 <= hour < 17:
            session = "NY_ACTIVE"
        elif 17 <= hour < 21:
            session = "NY_CLOSE"
        else:
            session = "ASIAN"
        
        info = cls.SESSIONS.get(session, cls.SESSIONS["ASIAN"])
        
        return {
            "session": session,
            "liquidity": "HIGH" if info["spread_mult"] <= 1.0 else "LOW",
            "spread_multiplier": info["spread_mult"],
            "risk_multiplier": info["risk_mult"],
            "description": cls._session_desc(session),
        }
    
    @staticmethod
    def _session_desc(session: str) -> str:
        descs = {
            "OVERLAP": "London + NY overlap — likuiditas tertinggi, spread terendah",
            "LONDON_OPEN": "London Open — volume naik, momentum breakout",
            "NY_OPEN": "NY Open — volatilitas tinggi, data AS",
            "ASIAN": "Asian session — range kecil, noise tinggi",
            "NY_CLOSE": "NY Close — likuiditas menurun, potensi reversal",
            "LONDON_ACTIVE": "London aktif — pergerakan stabil",
            "NY_ACTIVE": "NY aktif — pergerakan stabil",
        }
        return descs.get(session, "")


class AdaptiveRiskEngine:
    """
    Risk Engine Adaptif — menyesuaikan SL, TP, R:R, dan posisi
    berdasarkan kondisi pasar XAUUSD real-time.
    """

    # R:R target berdasarkan regime + sesi
    RR_TABLE = {
        "TRENDING": {
            "HIGH": {"min": 3.5, "target": 5.0, "desc": "Trend kuat + likuiditas tinggi → incar R:R besar"},
            "MEDIUM": {"min": 3.0, "target": 4.0, "desc": "Trend jalan, likuiditas sedang → R:R solid"},
            "LOW": {"min": 2.5, "target": 3.0, "desc": "Trend tapi likuiditas rendah → R:R standar"},
        },
        "RANGING": {
            "HIGH": {"min": 2.0, "target": 2.5, "desc": "Range dengan likuiditas → ambil reversal cepat"},
            "MEDIUM": {"min": 1.8, "target": 2.2, "desc": "Range normal → R:R lebih rendah, exit cepat"},
            "LOW": {"min": 1.5, "target": 2.0, "desc": "Range + likuiditas rendah → skip atau R:R minimal"},
        },
        "VOLATILE": {
            "HIGH": {"min": 2.5, "target": 3.5, "desc": "Volatile + likuid → SL lebar, incar move besar"},
            "MEDIUM": {"min": 2.0, "target": 3.0, "desc": "Volatile normal → SL standar, R:R 1:3"},
            "LOW": {"min": 2.0, "target": 2.5, "desc": "Volatile tapi sepi → hati-hati, R:R minimal"},
        },
        "NEUTRAL": {
            "HIGH": {"min": 2.5, "target": 3.0, "desc": "Pasar normal, likuid tinggi → R:R standar"},
            "MEDIUM": {"min": 2.2, "target": 2.8, "desc": "Pasar normal → R:R menengah"},
            "LOW": {"min": 2.0, "target": 2.5, "desc": "Pasar normal, sepi → waspada"},
        },
    }

    def __init__(self, config: dict):
        cfg = config.get("risk", {})
        self.max_risk_pct = cfg.get("max_risk_pct", 1.5)
        self.default_max_concurrent = cfg.get("max_concurrent", 3)
        self.sl_buffer_atr = cfg.get("sl_buffer_atr_multiple", 1.5)

    def calculate(self, candidate: Dict, data: Dict) -> Dict[str, Any]:
        """
        Hitung semua parameter risiko secara adaptif berdasarkan konteks pasar.
        """
        direction = candidate.get("direction", "BUY").split("_")[0]
        entry = candidate.get("entry_price", 0)
        
        if not entry:
            return {"error": "Tidak ada harga entry"}
        
        # Kumpulkan konteks pasar
        technical = data
        regime = MarketRegime.detect(technical)
        session = SessionAnalyzer.analyze()
        atr_value = regime["atr_average"]
        
        # Hitung SL adaptif
        sl, sl_reason = self._adaptive_sl(candidate, technical, direction, atr_value, regime, session)
        sl_distance = abs(entry - sl)
        
        # Tentukan R:R target berdasarkan konteks
        rr_config = self._select_rr_target(regime, session)
        target_rr = rr_config["target"]
        min_rr = rr_config["min"]
        
        # Hitung TP
        tp = self._calculate_tp(entry, sl, direction, target_rr)
        tp_distance = abs(tp - entry)
        actual_rr = round(tp_distance / sl_distance, 2) if sl_distance > 0 else 0
        
        # Validasi R:R minimal
        if actual_rr < min_rr:
            log.warning(f"⚠️ R:R {actual_rr} < minimum {min_rr} untuk regime {regime['regime']}")
            # Coba TP lebih jauh
            tp = self._calculate_tp(entry, sl, direction, min_rr + 0.5)
            tp_distance = abs(tp - entry)
            actual_rr = round(tp_distance / sl_distance, 2) if sl_distance > 0 else 0
            if actual_rr < min_rr:
                return {"error": f"R:R {actual_rr} terlalu rendah untuk {regime['regime']}", "rr": actual_rr}
        
        # Hitung position size adaptif
        position = self._adaptive_position_size(entry, sl, regime, session)
        
        return {
            "entry": round(entry, 2),
            "stop_loss": round(sl, 2),
            "take_profit": round(tp, 2),
            "sl_distance_pips": round(sl_distance * 10, 1),
            "tp_distance_pips": round(tp_distance * 10, 1),
            "rr": actual_rr,
            "rr_target": target_rr,
            "rr_min": min_rr,
            "risk_pct": round(position["risk_pct"], 2),
            "position_size_units": round(position["units"], 4),
            "max_concurrent": position["max_concurrent"],
            "sl_reason": sl_reason,
            "atr_at_entry": round(atr_value, 2),
            "market_regime": regime["regime"],
            "session": session["session"],
            "risk_assessment": self._risk_assessment(actual_rr, regime, session),
            "rr_quality": self._grade_rr(actual_rr, rr_config),
        }

    def _adaptive_sl(self, candidate: Dict, technical: Dict, direction: str, 
                     atr: float, regime: Dict, session: Dict) -> Tuple[float, str]:
        """SL adaptif — menyesuaikan dengan konteks pasar."""
        tfs = technical.get("timeframes", {})
        entry = candidate.get("entry_price", 0)
        vol_level = regime["volatility_level"]
        
        # Cari level struktur terdekat
        if direction in ("BUY", "BULLISH"):
            # Cari swing low dari H4, H1, M15 (prioritas higher TF)
            for tf in ["H4", "H1", "M15"]:
                structure = tfs.get(tf, {}).get("structure", {})
                swing_low = structure.get("nearest_swing_low", {}).get("price")
                if swing_low and swing_low < entry:
                    # Beri buffer ATR sesuai volatilitas
                    buffer = atr * (0.3 + vol_level * 0.2)  # 0.5× s/d 1.3× ATR
                    sl = swing_low - buffer
                    return round(sl, 2), f"Below {tf} swing low {swing_low} + {buffer:.1f} buffer ({vol_level}/5 vol)"
            
            # Fallback: ATR-based
            sl_mult = 1.0 + vol_level * 0.3  # 1.3× s/d 2.5× ATR
            sl = entry - (atr * sl_mult)
            return round(sl, 2), f"ATR-based ({atr:.1f} × {sl_mult:.1f}) — volatilitas {vol_level}/5"
        
        else:  # SELL / BEARISH
            for tf in ["H4", "H1", "M15"]:
                structure = tfs.get(tf, {}).get("structure", {})
                swing_high = structure.get("nearest_swing_high", {}).get("price")
                if swing_high and swing_high > entry:
                    buffer = atr * (0.3 + vol_level * 0.2)
                    sl = swing_high + buffer
                    return round(sl, 2), f"Above {tf} swing high {swing_high} + {buffer:.1f} buffer ({vol_level}/5 vol)"
            
            sl_mult = 1.0 + vol_level * 0.3
            sl = entry + (atr * sl_mult)
            return round(sl, 2), f"ATR-based ({atr:.1f} × {sl_mult:.1f}) — volatilitas {vol_level}/5"

    def _select_rr_target(self, regime: Dict, session: Dict) -> Dict:
        """Pilih target R:R optimal berdasarkan regime + sesi."""
        reg = regime["regime"]
        liq = "HIGH" if session["liquidity"] == "HIGH" else "LOW"
        vol = regime["volatility_level"]
        
        # Map volatility ke kategori
        if vol >= 4:
            vol_cat = "HIGH"
        elif vol >= 2:
            vol_cat = "MEDIUM"
        else:
            vol_cat = "LOW"
        
        # Ambil dari tabel, fallback ke NEUTRAL
        table = self.RR_TABLE.get(reg, self.RR_TABLE["NEUTRAL"])
        
        # Coba HIGH dulu, fallback MEDIUM, lalu LOW
        for cat in [vol_cat, "MEDIUM", "LOW"]:
            if cat in table:
                return table[cat]
        
        return self.RR_TABLE["NEUTRAL"]["MEDIUM"]

    def _calculate_tp(self, entry: float, sl: float, direction: str, target_rr: float) -> float:
        """Hitung TP berdasarkan target R:R."""
        sl_distance = abs(entry - sl)
        tp_distance = sl_distance * target_rr
        if direction in ("BUY", "BULLISH"):
            return round(entry + tp_distance, 2)
        return round(entry - tp_distance, 2)

    def _adaptive_position_size(self, entry: float, sl: float, regime: Dict, session: Dict) -> Dict:
        """Ukuran posisi adaptif — turunkan risiko di kondisi buruk."""
        risk_per_unit = abs(entry - sl)
        if risk_per_unit <= 0:
            return {"units": 0, "risk_pct": 0, "max_concurrent": 0}
        
        # Base risk
        base_risk = self.max_risk_pct
        
        # Penyesuaian berdasarkan sesi
        session_mult = session.get("risk_multiplier", 1.0)
        
        # Penyesuaian berdasarkan regime
        regime_mult = 1.0
        if regime["regime"] == "RANGING":
            regime_mult = 0.8  # Turunkan 20% di range (lebih noise)
        elif regime["regime"] == "VOLATILE":
            regime_mult = 0.7  # Turunkan 30% di volatile
        elif regime["regime"] == "TRENDING":
            regime_mult = 1.1  # Naikkan 10% di trend kuat
        
        # Final risk percentage
        final_risk = base_risk * session_mult * regime_mult
        final_risk = min(2.0, max(0.5, final_risk))  # Batas 0.5% - 2.0%
        
        # Max concurrent (lebih sedikit di kondisi sulit)
        if regime["regime"] == "TRENDING" and session["liquidity"] == "HIGH":
            max_conc = min(4, self.default_max_concurrent + 1)
        elif regime["regime"] == "RANGING":
            max_conc = max(1, self.default_max_concurrent - 1)
        else:
            max_conc = self.default_max_concurrent
        
        return {
            "units": final_risk / risk_per_unit * 100,  # per $100 balance
            "risk_pct": round(final_risk, 2),
            "max_concurrent": max_conc,
        }

    def _risk_assessment(self, rr: float, regime: Dict, session: Dict) -> str:
        """Penilaian risiko keseluruhan."""
        score = 0
        if rr >= 3.0: score += 2
        elif rr >= 2.5: score += 1
        if regime["regime"] == "TRENDING": score += 1
        if session["liquidity"] == "HIGH": score += 1
        if regime["volatility_level"] <= 3: score += 1
        
        if score >= 4: return "RENDAH"
        elif score >= 2: return "SEDANG"
        return "TINGGI — Hati-hati"

    @staticmethod
    def _grade_rr(rr: float, rr_config: Dict) -> str:
        """Grade kualitas R:R."""
        target = rr_config["target"]
        if rr >= target: return "EXCELLENT"
        if rr >= target * 0.8: return "GOOD"
        return "ADEQUATE"
