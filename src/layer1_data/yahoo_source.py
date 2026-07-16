"""
Yahoo Finance data source (free, unlimited).
Provides XAUUSD=X and GC=F futures data.
"""
import logging
from typing import Optional
import pandas as pd

log = logging.getLogger("yahoo_source")

class YahooFinanceSource:
    """Yahoo Finance connector for XAUUSD data."""

    def __init__(self, config: dict):
        self.symbol = "XAUUSD=X"
        self.futures_symbol = "GC=F"
        self.timeframes = {
            "M5": "5m",
            "M15": "15m",
            "H1": "1h",
            "H4": "4h",
            "D1": "1d",
        }

    def fetch_ohlcv(self, tf: str = "M15", period: str = "5d") -> Optional[dict]:
        """
        Fetch OHLCV data from Yahoo Finance.
        
        Args:
            tf: Timeframe (M5, M15, H1, H4, D1)
            period: Lookback period (1d, 5d, 1mo, 3mo, etc.)
        
        Returns:
            dict with candles list and metadata
        """
        try:
            import yfinance as yf

            interval = self.timeframes.get(tf, "15m")
            ticker = yf.Ticker(self.symbol)
            df = ticker.history(period=period, interval=interval)

            if df.empty:
                log.warning("⚠️ Empty data from Yahoo Finance")
                return None

            candles = []
            for idx, row in df.iterrows():
                candles.append({
                    "timestamp": idx.isoformat(),
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": int(row["Volume"]),
                })

            return {
                "candles": candles,
                "current_price": float(df["Close"].iloc[-1]),
                "source": "yfinance",
                "timeframe": tf,
                "symbol": self.symbol,
            }

        except ImportError:
            log.error("yfinance not installed. Run: pip install yfinance")
            return None
        except Exception as e:
            log.error(f"Yahoo Finance error: {e}")
            return None
