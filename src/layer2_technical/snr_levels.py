"""
SNR — Support & Resistance Levels.
Deteksi level-level kunci: swing highs/lows, round numbers,
previous session levels, multi-TF confluence.
Setiap level punya strength score.
"""
import logging
from typing import List, Dict, Any, Tuple
from collections import defaultdict

log = logging.getLogger("snr")


class SNRDetector:
    """Support & Resistance Level Detection — presisi tinggi."""

    def __init__(self, config: dict):
        self.config = config
        self.round_number_threshold = 10  # $10 untuk XAUUSD
        self.halfway_threshold = 5        # $5 level (XXXX.5)

    def analyze(self, candles: List[Dict], timeframe: str = "H1") -> Dict[str, Any]:
        """Full SNR analysis."""
        if not candles or len(candles) < 20:
            return {"error": "Insufficient data"}

        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        closes = [c["close"] for c in candles]
        current_price = closes[-1]

        levels = []

        # 1. Swing High/Low Levels
        levels.extend(self._swing_levels(highs, "RESISTANCE", current_price))
        levels.extend(self._swing_levels(lows, "SUPPORT", current_price))

        # 2. Round Numbers
        levels.extend(self._round_number_levels(current_price, highs, lows))

        # 3. Previous Session Levels
        session_levels = self._session_levels(highs, lows, closes, current_price)
        levels.extend(session_levels)

        # 4. Multi-timeframe confluence (simulasi dari TF ini)
        levels = self._merge_close_levels(levels)

        # Sort by strength, then distance
        levels.sort(key=lambda x: (-x["strength"], x["distance_pct"]))

        # Nearest support & resistance
        supports = [l for l in levels if l["type"] == "SUPPORT" and l["price"] < current_price]
        resistances = [l for l in levels if l["type"] == "RESISTANCE" and l["price"] > current_price]

        nearest_support = max(supports, key=lambda x: x["price"]) if supports else None
        nearest_resistance = min(resistances, key=lambda x: x["price"]) if resistances else None

        return {
            "all_levels": levels[:15],  # top 15
            "nearest_support": nearest_support,
            "nearest_resistance": nearest_resistance,
            "key_zone_support": {
                "low": round(nearest_support["price"] - (nearest_support["strength"] * 0.5), 2) if nearest_support else 0,
                "high": round(nearest_support["price"] + (nearest_support["strength"] * 0.5), 2) if nearest_support else 0,
            } if nearest_support else None,
            "key_zone_resistance": {
                "low": round(nearest_resistance["price"] - (nearest_resistance["strength"] * 0.5), 2) if nearest_resistance else 0,
                "high": round(nearest_resistance["price"] + (nearest_resistance["strength"] * 0.5), 2) if nearest_resistance else 0,
            } if nearest_resistance else None,
            "current_price": current_price,
        }

    # ── 1. SWING LEVELS ─────────────────────────────────
    def _swing_levels(self, prices: List[float], level_type: str, current: float) -> List[Dict]:
        """Deteksi swing high/low levels dengan strength."""
        levels = []
        lookback = min(60, len(prices))
        
        for i in range(2, lookback - 2):
            idx = len(prices) - lookback + i
            if idx < 2 or idx >= len(prices) - 2:
                continue
            
            is_swing = True
            for offset in [1, 2]:
                if idx + offset >= len(prices) or idx - offset < 0:
                    is_swing = False
                    break
                if level_type == "RESISTANCE":
                    if not (prices[idx] > prices[idx - offset] and prices[idx] > prices[idx + offset]):
                        is_swing = False
                else:
                    if not (prices[idx] < prices[idx - offset] and prices[idx] < prices[idx + offset]):
                        is_swing = False
            
            if not is_swing:
                continue

            # Strength: lebih banyak sentuhan = lebih kuat
            touch_count = 1
            for j in range(len(prices)):
                if j == idx:
                    continue
                if level_type == "RESISTANCE":
                    if abs(prices[j] - prices[idx]) / prices[idx] < 0.002:
                        touch_count += 1
                else:
                    if abs(prices[j] - prices[idx]) / prices[idx] < 0.002:
                        touch_count += 1

            # Semakin baru semakin relevan
            recency_bonus = max(0, 3 - (len(prices) - idx) / 20)

            levels.append({
                "price": round(prices[idx], 2),
                "type": level_type,
                "strength": min(5, touch_count + int(recency_bonus)),
                "source": "swing",
                "touch_count": touch_count,
                "distance_pct": round((prices[idx] - current) / current * 100, 2),
            })

        return levels

    # ── 2. ROUND NUMBERS ────────────────────────────────
    def _round_number_levels(self, current: float, highs: List[float], lows: List[float]) -> List[Dict]:
        """Psychological round numbers + halfway levels."""
        levels = []
        base = int(current / 100) * 100  # 2300, 2400, etc.

        for offset in range(-300, 301, 50):  # dari -300 sampai +300 dengan step 50
            level = base + offset
            if level <= 0:
                continue

            # Test apakah level ini relevan (pernah disentuh)
            touched = False
            touch_count = 0
            for h, l in zip(highs, lows):
                if l <= level <= h:
                    touched = True
                    touch_count += 1

            if not touched and abs(level - current) > 20:
                continue  # skip level yang tidak relevan dan jauh

            level_type = "RESISTANCE" if level > current else "SUPPORT"
            is_halfway = level % 50 == 0  # 2350, 2400, etc.
            strength = min(5, 2 + touch_count + (2 if is_halfway else 0))

            levels.append({
                "price": level,
                "type": level_type,
                "strength": strength,
                "source": "round_number",
                "touch_count": touch_count,
                "distance_pct": round((level - current) / current * 100, 2),
            })

        return levels

    # ── 3. SESSION LEVELS ───────────────────────────────
    def _session_levels(self, highs: List[float], lows: List[float], 
                         closes: List[float], current: float) -> List[Dict]:
        """Previous session high, low, close."""
        levels = []
        if len(closes) < 2:
            return levels

        # Previous candle/period
        prev_high = highs[-2] if len(highs) > 1 else highs[-1]
        prev_low = lows[-2] if len(lows) > 1 else lows[-1]
        prev_close = closes[-2] if len(closes) > 1 else closes[-1]

        session_levels = [
            ("PREV_HIGH", prev_high, "RESISTANCE", 2),
            ("PREV_LOW", prev_low, "SUPPORT", 2),
            ("PREV_CLOSE", prev_close, "RESISTANCE" if current > prev_close else "SUPPORT", 1),
        ]

        for name, price, ltype, base_str in session_levels:
            if price <= 0:
                continue
            levels.append({
                "price": round(price, 2),
                "type": ltype,
                "strength": base_str,
                "source": name.lower(),
                "touch_count": 0,
                "distance_pct": round((price - current) / current * 100, 2),
            })

        return levels

    # ── 4. MERGE CLOSE LEVELS ───────────────────────────
    def _merge_close_levels(self, levels: List[Dict], merge_pct: float = 0.001) -> List[Dict]:
        """Merge level yang terlalu dekat (dalam 0.1%)."""
        if not levels:
            return []
        
        sorted_levels = sorted(levels, key=lambda x: x["price"])
        merged = []
        current_group = [sorted_levels[0]]

        for lvl in sorted_levels[1:]:
            if abs(lvl["price"] - current_group[-1]["price"]) / (current_group[-1]["price"] or 1) < merge_pct:
                current_group.append(lvl)
            else:
                merged.append(self._merge_group(current_group))
                current_group = [lvl]

        merged.append(self._merge_group(current_group))
        return merged

    @staticmethod
    def _merge_group(group: List[Dict]) -> Dict:
        """Merge group of close levels."""
        prices = [l["price"] for l in group]
        avg_price = sum(prices) / len(prices)
        
        # Strength = max strength + bonus untuk multiple sources
        max_strength = max(l["strength"] for l in group)
        source_bonus = min(3, len(set(l["source"] for l in group)))
        
        return {
            "price": round(avg_price, 2),
            "type": max(set(l["type"] for l in group), key=lambda x: sum(1 for l2 in group if l2["type"] == x)),
            "strength": min(5, max_strength + source_bonus),
            "source": "+".join(set(l["source"] for l in group)),
            "touch_count": sum(l.get("touch_count", 1) for l in group),
            "distance_pct": group[0]["distance_pct"],  # approximate
        }
