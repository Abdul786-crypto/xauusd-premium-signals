"""
GoldAPI.io data source (free tier: 50 req/month).
Provides spot XAU/USD price.
"""
import logging
from typing import Optional

log = logging.getLogger("goldapi")


class GoldAPISource:
    """GoldAPI.io connector for XAU spot price."""

    def __init__(self, config: dict, api_key: str = ""):
        self.api_key = api_key
        self.base_url = "https://www.goldapi.io/api/XAU/USD"

    def fetch_ohlcv(self, tf: str = "M15") -> Optional[dict]:
        """Fetch current gold spot price from GoldAPI."""
        if not self.api_key:
            log.warning("⚠️ No GoldAPI key configured")
            return {"error": "No API key"}

        try:
            import requests

            headers = {
                "x-access-token": self.api_key,
                "Content-Type": "application/json",
            }
            resp = requests.get(self.base_url, headers=headers, timeout=10)
            data = resp.json()

            if "price" not in data:
                return {"error": data.get("message", "Unknown")}

            price = float(data["price"])
            return {
                "candles": [{"timestamp": "", "open": price, "high": price, "low": price, "close": price}],
                "current_price": price,
                "source": "goldapi",
                "timeframe": tf,
                "bid": float(data.get("bid", price)),
                "ask": float(data.get("ask", price)),
                "high_24h": float(data.get("high", price)),
                "low_24h": float(data.get("low", price)),
            }

        except Exception as e:
            log.error(f"GoldAPI error: {e}")
            return {"error": str(e)}
