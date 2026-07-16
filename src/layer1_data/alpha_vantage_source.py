"""
Alpha Vantage data source (free tier: 25 req/day).
Used as fallback when Yahoo Finance fails.
"""
import logging
from typing import Optional
from datetime import datetime, timedelta

log = logging.getLogger("alphavantage")


class AlphaVantageSource:
    """Alpha Vantage connector for XAU/USD forex data."""

    def __init__(self, config: dict, api_key: str = ""):
        self.api_key = api_key
        self.base_url = "https://www.alphavantage.co/query"

    def fetch_ohlcv(self, tf: str = "M15") -> Optional[dict]:
        """Fetch intraday XAU/USD data."""
        if not self.api_key:
            log.warning("⚠️ No Alpha Vantage API key configured")
            return {"error": "No API key"}

        try:
            import requests

            interval_map = {"M5": "5min", "M15": "15min", "H1": "60min"}
            interval = interval_map.get(tf, "15min")

            params = {
                "function": "FX_INTRADAY",
                "from_symbol": "XAU",
                "to_symbol": "USD",
                "interval": interval,
                "apikey": self.api_key,
                "outputsize": "compact",
            }

            resp = requests.get(self.base_url, params=params, timeout=15)
            data = resp.json()

            if "Time Series FX" not in data:
                log.warning(f"Alpha Vantage: {data.get('Note', 'Unknown error')}")
                return {"error": str(data.get("Note", "Unknown"))}

            series_key = [k for k in data.keys() if "Time Series" in k][0]
            ts = data[series_key]

            candles = []
            for timestamp_str, values in sorted(ts.items())[:100]:
                candles.append({
                    "timestamp": timestamp_str,
                    "open": float(values["1. open"]),
                    "high": float(values["2. high"]),
                    "low": float(values["3. low"]),
                    "close": float(values["4. close"]),
                })

            return {
                "candles": candles,
                "current_price": candles[-1]["close"] if candles else None,
                "source": "alphavantage",
                "timeframe": tf,
            }

        except Exception as e:
            log.error(f"Alpha Vantage error: {e}")
            return {"error": str(e)}
