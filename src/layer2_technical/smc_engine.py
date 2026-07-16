"""
SMC ENGINE v2 — Smart Money Concepts presisi tinggi.
- Order Blocks: mitigasi tracking, fresh detection
- Fair Value Gaps: gap detection dengan wick/candle body
- Liquidity Pools: cluster detection + sweep
- Premium/Discount: Fibonacci akurat
- Imbalance / Inefficiency
"""
import logging
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass

log = logging.getLogger("smc_engine")


@dataclass
class OrderBlock:
    type: str  # BULLISH_OB / BEARISH_OB
    zone_high: float
    zone_low: float
    mitigated: bool
    mitigation_price: Optional[float] = None
    strength: int = 1  # 1-5
    created_at_idx: int = 0
    mitgated_at_idx: Optional[int] = None
    candle_body_ratio: float = 0.0  # bearish/bullish body strength


@dataclass
class FVG:
    type: str  # BULLISH_FVG / BEARISH_FVG
    gap_high: float
    gap_low: float
    filled: bool
    size: float
    created_at_idx: int = 0
    filled_at_idx: Optional[int] = None
    is_body_gap: bool = False  # gap in body (not just wick)


class SMCEngine:
    """SMC Analysis — presisi, multi-TF, mitigation tracking."""

    def __init__(self, config: dict):
        self.config = config
        self.min_ob_strength = 3  # minimum consecutive candles for OB confirmation

    def analyze(self, candles: List[Dict], structure: Dict = None) -> Dict[str, Any]:
        """Full SMC analysis pipeline."""
        if not candles or len(candles) < 20:
            return {"error": "Insufficient data for SMC analysis"}

        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        closes = [c["close"] for c in candles]
        opens = [c["open"] for c in candles]

        order_blocks = self._find_order_blocks(candles, highs, lows, closes, opens)
        fvgs = self._find_fvg(candles, highs, lows, closes, opens)
        liquidity = self._find_liquidity_pools(highs, lows, closes)
        premium_discount = self._premium_discount_zones(highs, lows, closes)
        imbalances = self._find_imbalances(highs, lows, closes, opens)

        return {
            "order_blocks": order_blocks,
            "fair_value_gaps": fvgs,
            "liquidity_pools": liquidity,
            "premium_discount_zone": premium_discount,
            "imbalances": imbalances,
            "current_price": closes[-1],
            "summary": self._smc_summary(order_blocks, fvgs, premium_discount, closes[-1]),
        }

    # ── ORDER BLOCKS ────────────────────────────────────
    def _find_order_blocks(self, candles, highs, lows, closes, opens) -> List[Dict]:
        """
        Order Block detection presisi:
        - Bullish OB: bearish candle yang segera diikuti 2+ bullish candle kuat
        - Bearish OB: bullish candle yang segera diikuti 2+ bearish candle kuat
        - OB zone = entire candle range (bukan hanya body)
        - Strength = jumlah impulsif candle setelahnya
        - Mitigasi = harga sudah masuk zone OB
        """
        obs = []
        current_price = closes[-1]

        for i in range(2, len(candles) - 2):
            # ── Bullish OB ──
            # Candle i harus bearish, dan candle i+1, i+2 harus bullish
            if (closes[i] < opens[i] and  # bearish candle
                closes[i+1] > opens[i+1] and  # bullish follow-through
                closes[i+2] > opens[i+2]):    # bullish confirmation
                
                # OB zone = range candle (high-low)
                zone_high = highs[i]
                zone_low = lows[i]
                
                # Strength: jumlah candle bullish berturut-turut
                strength = 1
                for j in range(i+1, min(i+5, len(candles))):
                    if closes[j] > opens[j]:
                        strength += 1
                    else:
                        break
                
                # Body ratio bearish candle
                body = abs(closes[i] - opens[i])
                total_range = highs[i] - lows[i]
                body_ratio = body / total_range if total_range > 0 else 0.5
                
                # Mitigasi: cek apakah harga sudah masuk zone lagi
                mitigated = False
                mit_price = None
                for j in range(i+3, len(candles)):
                    if lows[j] <= zone_high and highs[j] >= zone_low:
                        mitigated = True
                        mit_price = lows[j] if closes[j] > opens[j] else highs[j]
                        break
                
                obs.append({
                    "type": "BULLISH_OB",
                    "zone_high": round(zone_high, 2),
                    "zone_low": round(zone_low, 2),
                    "zone_mid": round((zone_high + zone_low) / 2, 2),
                    "mitigated": mitigated,
                    "mitigation_price": round(mit_price, 2) if mit_price else None,
                    "strength": min(strength, 5),
                    "body_ratio": round(body_ratio, 2),
                    "fresh": not mitigated,
                    "distance_pct": round((current_price - zone_low) / zone_low * 100, 2),
                })

            # ── Bearish OB ──
            elif (closes[i] > opens[i] and  # bullish candle
                  closes[i+1] < opens[i+1] and  # bearish follow-through
                  closes[i+2] < opens[i+2]):    # bearish confirmation
                
                zone_high = highs[i]
                zone_low = lows[i]
                
                strength = 1
                for j in range(i+1, min(i+5, len(candles))):
                    if closes[j] < opens[j]:
                        strength += 1
                    else:
                        break
                
                body = abs(closes[i] - opens[i])
                total_range = highs[i] - lows[i]
                body_ratio = body / total_range if total_range > 0 else 0.5
                
                mitigated = False
                mit_price = None
                for j in range(i+2, len(candles)):
                    if lows[j] <= zone_high and highs[j] >= zone_low:
                        mitigated = True
                        mit_price = highs[j] if closes[j] > opens[j] else lows[j]
                        break
                
                obs.append({
                    "type": "BEARISH_OB",
                    "zone_high": round(zone_high, 2),
                    "zone_low": round(zone_low, 2),
                    "zone_mid": round((zone_high + zone_low) / 2, 2),
                    "mitigated": mitigated,
                    "mitigation_price": round(mit_price, 2) if mit_price else None,
                    "strength": min(strength, 5),
                    "body_ratio": round(body_ratio, 2),
                    "fresh": not mitigated,
                    "distance_pct": round((current_price - zone_high) / zone_high * 100, 2),
                })

        # Urutkan: fresh OB lebih dulu, lalu yang terkuat
        obs.sort(key=lambda x: (0 if x["fresh"] else 1, -x["strength"]))
        return obs[:8]  # max 8 OB

    # ── FAIR VALUE GAPS ─────────────────────────────────
    def _find_fvg(self, candles, highs, lows, closes, opens) -> List[Dict]:
        """
        FVG detection:
        - Bullish FVG: low[i+1] > high[i-1] (gap naik)
        - Bearish FVG: high[i+1] < low[i-1] (gap turun)
        - Cek juga body gap (bukan hanya wick)
        """
        fvgs = []
        current_price = closes[-1]

        for i in range(1, len(candles) - 1):
            # ── Bullish FVG ──
            if lows[i+1] > highs[i-1]:
                gap_high = lows[i+1]
                gap_low = highs[i-1]
                gap_size = gap_high - gap_low
                
                # Cek apakah sudah filled
                filled = False
                for j in range(i+2, len(candles)):
                    if highs[j] >= gap_low and lows[j] <= gap_high:
                        filled = True
                        break
                
                # Body gap?
                body_gap = min(closes[i+1], opens[i+1]) > max(closes[i-1], opens[i-1])
                
                fvgs.append({
                    "type": "BULLISH_FVG",
                    "gap_high": round(gap_high, 2),
                    "gap_low": round(gap_low, 2),
                    "gap_mid": round((gap_high + gap_low) / 2, 2),
                    "size": round(gap_size, 2),
                    "size_pips": round(gap_size * 10, 1),
                    "filled": filled,
                    "is_body_gap": body_gap,
                    "fresh": not filled,
                    "distance_pct": round((current_price - gap_high) / gap_high * 100, 2),
                })

            # ── Bearish FVG ──
            elif highs[i+1] < lows[i-1]:
                gap_high = lows[i-1]
                gap_low = highs[i+1]
                gap_size = gap_high - gap_low
                
                filled = False
                for j in range(i+2, len(candles)):
                    if highs[j] >= gap_low and lows[j] <= gap_high:
                        filled = True
                        break
                
                body_gap = max(closes[i+1], opens[i+1]) < min(closes[i-1], opens[i-1])
                
                fvgs.append({
                    "type": "BEARISH_FVG",
                    "gap_high": round(gap_high, 2),
                    "gap_low": round(gap_low, 2),
                    "gap_mid": round((gap_high + gap_low) / 2, 2),
                    "size": round(gap_size, 2),
                    "size_pips": round(gap_size * 10, 1),
                    "filled": filled,
                    "is_body_gap": body_gap,
                    "fresh": not filled,
                    "distance_pct": round((current_price - gap_low) / gap_low * 100, 2),
                })

        fvgs.sort(key=lambda x: (0 if x["fresh"] else 1, -x["size"]))
        return fvgs[:5]

    # ── LIQUIDITY POOLS ─────────────────────────────────
    def _find_liquidity_pools(self, highs, lows, closes) -> Dict[str, Any]:
        """
        Liquidity pool detection:
        - Buy-side liquidity: cluster of swing highs (stops above)
        - Sell-side liquidity: cluster of swing lows (stops below)
        - Gunakan clustering sederhana: harga dalam range 0.15% dari yang lain
        """
        # Swing highs (lookback 50)
        lookback = min(50, len(highs))
        swing_highs = []
        swing_lows = []
        
        for i in range(2, lookback - 2):
            idx = len(highs) - lookback + i
            if idx < 2 or idx >= len(highs) - 2:
                continue
            if (highs[idx] > highs[idx-1] and highs[idx] > highs[idx-2] and
                highs[idx] > highs[idx+1] and highs[idx] > highs[idx+2]):
                swing_highs.append(highs[idx])
            if (lows[idx] < lows[idx-1] and lows[idx] < lows[idx-2] and
                lows[idx] < lows[idx+1] and lows[idx] < lows[idx+2]):
                swing_lows.append(lows[idx])

        # Cluster detection (threshold 0.15% untuk XAUUSD ≈ $3-4)
        threshold = closes[-1] * 0.0015 if closes else 3.0
        
        def find_clusters(prices: List[float]) -> List[Dict]:
            if not prices:
                return []
            clusters = []
            used = set()
            for i, p1 in enumerate(prices):
                if i in used:
                    continue
                group = [p1]
                used.add(i)
                for j, p2 in enumerate(prices):
                    if j in used:
                        continue
                    if abs(p1 - p2) <= threshold:
                        group.append(p2)
                        used.add(j)
                if len(group) >= 1:
                    clusters.append({
                        "level": round(sum(group) / len(group), 2),
                        "strength": len(group),
                        "high": round(max(group), 2),
                        "low": round(min(group), 2),
                    })
            return sorted(clusters, key=lambda x: -x["strength"])

        buy_side = find_clusters(swing_highs)
        sell_side = find_clusters(swing_lows)

        current = closes[-1] if closes else 0

        return {
            "buy_side": buy_side[:3],
            "sell_side": sell_side[:3],
            "nearest_buy_side": min([b["level"] for b in buy_side], key=lambda x: abs(x - current)) if buy_side else None,
            "nearest_sell_side": min([s["level"] for s in sell_side], key=lambda x: abs(x - current)) if sell_side else None,
            "sweep_zone": {
                "above": round(min([b["high"] for b in buy_side]) if buy_side else current * 1.01, 2),
                "below": round(max([s["low"] for s in sell_side]) if sell_side else current * 0.99, 2),
            },
        }

    # ── PREMIUM / DISCOUNT ZONES ────────────────────────
    def _premium_discount_zones(self, highs, lows, closes) -> Dict[str, Any]:
        """Fibonacci-based Premium/Discount zones."""
        lookback = min(60, len(highs))
        swing_high = max(highs[-lookback:])
        swing_low = min(lows[-lookback:])
        range_total = swing_high - swing_low
        current = closes[-1]

        if range_total == 0:
            return {"zone": "NEUTRAL", "ratio": 0.5}

        # Golden ratio 0.618
        fib_0618 = swing_low + range_total * 0.618
        fib_05 = swing_low + range_total * 0.5
        fib_0382 = swing_low + range_total * 0.382
        fib_0786 = swing_low + range_total * 0.786  # deep retracement

        # Premium: > 0.5 (mahal, sell zone)
        # Discount: < 0.5 (murah, buy zone)
        ratio = (current - swing_low) / range_total

        if current >= fib_0618:
            zone = "PREMIUM"
            sub_zone = "EXTREME_PREMIUM" if current > swing_high - range_total * 0.1 else "PREMIUM"
        elif current >= fib_05:
            zone = "PREMIUM"
            sub_zone = "LIGHT_PREMIUM"
        elif current >= fib_0382:
            zone = "DISCOUNT"
            sub_zone = "LIGHT_DISCOUNT"
        else:
            zone = "DISCOUNT"
            sub_zone = "EXTREME_DISCOUNT" if current < swing_low + range_total * 0.1 else "DISCOUNT"

        return {
            "zone": zone,
            "sub_zone": sub_zone,
            "ratio": round(ratio, 3),
            "swing_high": round(swing_high, 2),
            "swing_low": round(swing_low, 2),
            "midpoint": round(fib_05, 2),
            "fib_0382": round(fib_0382, 2),
            "fib_0618": round(fib_0618, 2),
            "fib_0786": round(fib_0786, 2),
            "discount_buy_zone": round(swing_low + range_total * 0.3, 2),
            "premium_sell_zone": round(swing_low + range_total * 0.7, 2),
        }

    # ── IMBALANCE ───────────────────────────────────────
    def _find_imbalances(self, highs, lows, closes, opens) -> List[Dict]:
        """Detect momentum imbalance (large body candles)."""
        imbalances = []
        avg_body = sum(abs(c - o) for c, o in zip(closes[-20:], opens[-20:])) / 20 if len(closes) >= 20 else 0
        
        for i in range(max(1, len(closes) - 10), len(closes)):
            body = abs(closes[i] - opens[i])
            if avg_body > 0 and body > avg_body * 2.0:
                imbalances.append({
                    "index": i,
                    "type": "BULLISH_IMBALANCE" if closes[i] > opens[i] else "BEARISH_IMBALANCE",
                    "size": round(body, 2),
                    "ratio_vs_avg": round(body / avg_body, 1),
                })
        
        return imbalances[-3:]

    # ── SUMMARY ─────────────────────────────────────────
    def _smc_summary(self, obs, fvgs, premium_discount, current_price) -> Dict[str, Any]:
        """SMC summary: overall bias dari SMC."""
        bullish_signals = 0
        bearish_signals = 0

        # Fresh bullish OB → bullish
        for ob in obs:
            if ob["type"] == "BULLISH_OB" and ob["fresh"] and ob["distance_pct"] < 1.0:
                bullish_signals += ob["strength"]
            if ob["type"] == "BEARISH_OB" and ob["fresh"] and abs(ob["distance_pct"]) < 1.0:
                bearish_signals += ob["strength"]

        # Fresh FVGs
        for fvg in fvgs:
            if fvg["type"] == "BULLISH_FVG" and fvg["fresh"]:
                bullish_signals += 1
            if fvg["type"] == "BEARISH_FVG" and fvg["fresh"]:
                bearish_signals += 1

        # Premium/Discount
        if premium_discount.get("zone") == "DISCOUNT":
            bullish_signals += 2
        elif premium_discount.get("zone") == "PREMIUM":
            bearish_signals += 2

        bias = "BULLISH" if bullish_signals > bearish_signals else ("BEARISH" if bearish_signals > bullish_signals else "NEUTRAL")
        score = max(bullish_signals, bearish_signals) / (bullish_signals + bearish_signals + 0.01) * 100

        return {
            "bias": bias,
            "signal_score": round(score),
            "bullish_weight": bullish_signals,
            "bearish_weight": bearish_signals,
        }
