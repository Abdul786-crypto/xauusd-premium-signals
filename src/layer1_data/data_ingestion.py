"""
LAYER 1 — Data Ingestion Orchestrator
Manages multiple free data sources with fallback chain & consensus pricing.
"""
import logging
from typing import Optional, Dict, Any
from .yahoo_source import YahooFinanceSource
from .alpha_vantage_source import AlphaVantageSource
from .goldapi_source import GoldAPISource
from .news_sources import NewsCollector

log = logging.getLogger("data_ingestion")


class DataIngestionOrchestrator:
    """Orchestrates data collection from multiple sources with redundancy."""

    def __init__(self, config: dict):
        self.config = config
        sources_cfg = config.get("sources", {})
        self.primary_name = sources_cfg.get("primary", "yfinance")
        self.fallback_names = sources_cfg.get("fallback", [])
        self.api_keys = sources_cfg.get("api_keys", {})

        # Initialize sources
        self.sources = {
            "yfinance": YahooFinanceSource(config),
            "alphavantage": AlphaVantageSource(config, self.api_keys.get("alpha_vantage", "")),
            "goldapi": GoldAPISource(config, self.api_keys.get("goldapi", "")),
        }
        self.news = NewsCollector(config, self.api_keys)

        # Priority order
        self.source_order = [self.primary_name] + [
            s for s in self.fallback_names if s != self.primary_name
        ]

    def collect_all(self) -> Optional[Dict[str, Any]]:
        """Collect price data from primary source, fallback if needed."""
        result = None
        errors = []

        for src_name in self.source_order:
            if src_name not in self.sources:
                continue
            try:
                log.info(f"📡 Fetching from {src_name}...")
                result = self.sources[src_name].fetch_ohlcv()
                if result and not result.get("error"):
                    log.info(f"✅ Data from {src_name}: {len(result.get('candles', []))} candles")
                    break
                else:
                    errors.append(f"{src_name}: {result.get('error', 'no data')}")
            except Exception as e:
                errors.append(f"{src_name}: {str(e)}")
                log.warning(f"⚠️ {src_name} failed: {e}")

        if not result:
            log.error(f"❌ All sources failed: {' | '.join(errors)}")
            return {"error": "All data sources unavailable", "details": errors}

        result["_source"] = src_name
        return result

    def collect_news(self) -> Optional[Dict[str, Any]]:
        """Collect news & economic calendar data."""
        try:
            return self.news.collect()
        except Exception as e:
            log.warning(f"⚠️ News collection failed: {e}")
            return None
