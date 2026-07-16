"""
News & Economic Calendar collector.
Free sources: GNews API, NewsAPI (free tier), RSS feeds.
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

log = logging.getLogger("news_sources")


class NewsCollector:
    """Collects gold-related news and economic calendar data."""

    def __init__(self, config: dict, api_keys: dict):
        self.api_keys = api_keys
        self.gold_keywords = [
            "gold", "xauusd", "xau", "precious metals", "bullion",
            "federal reserve", "fed", "interest rate", "inflation",
            "cpi", "nonfarm payrolls", "nfp", "dxy", "dollar index",
            "safe haven", "geopolitical", "sanctions", "tariff",
        ]

    def collect(self) -> Dict[str, Any]:
        """Collect all news & calendar data."""
        result = {
            "news_articles": [],
            "sentiment_score": 0.0,
            "economic_events": [],
            "top_headlines": [],
        }

        # Try GNews first
        news = self._fetch_gnews()
        if news:
            result["news_articles"] = news[:10]

        # Try NewsAPI as backup
        if not news:
            news = self._fetch_newsapi()
            if news:
                result["news_articles"] = news[:10]

        # Analyze sentiment
        if result["news_articles"]:
            scores = [a.get("sentiment", 0) for a in result["news_articles"] if a.get("sentiment")]
            result["sentiment_score"] = sum(scores) / len(scores) if scores else 0.0
            result["top_headlines"] = [a["title"] for a in result["news_articles"][:5]]

        return result

    def _fetch_gnews(self) -> Optional[list]:
        """Fetch from GNews API (free tier)."""
        api_key = self.api_keys.get("gnews", "")
        if not api_key:
            return None

        try:
            import requests
            url = "https://gnews.io/api/v4/search"
            params = {
                "q": "gold OR XAUUSD OR 'federal reserve'",
                "lang": "en",
                "max": 10,
                "apikey": api_key,
                "sortby": "publishedAt",
            }
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()

            articles = []
            for item in data.get("articles", []):
                articles.append({
                    "title": item.get("title", ""),
                    "source": item.get("source", {}).get("name", ""),
                    "published": item.get("publishedAt", ""),
                    "url": item.get("url", ""),
                    "sentiment": self._score_sentiment(item.get("title", "")),
                })
            log.info(f"📰 GNews: {len(articles)} articles")
            return articles

        except Exception as e:
            log.warning(f"GNews error: {e}")
            return None

    def _fetch_newsapi(self) -> Optional[list]:
        """Fetch from NewsAPI (free tier: 100 req/day)."""
        api_key = self.api_keys.get("newsapi", "")
        if not api_key:
            return None

        try:
            import requests
            url = "https://newsapi.org/v2/everything"
            params = {
                "q": "gold price OR XAUUSD",
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": 10,
                "apiKey": api_key,
            }
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()

            articles = []
            for item in data.get("articles", []):
                articles.append({
                    "title": item.get("title", ""),
                    "source": item.get("source", {}).get("name", ""),
                    "published": item.get("publishedAt", ""),
                    "url": item.get("url", ""),
                    "sentiment": self._score_sentiment(item.get("title", "")),
                })
            log.info(f"📰 NewsAPI: {len(articles)} articles")
            return articles

        except Exception as e:
            log.warning(f"NewsAPI error: {e}")
            return None

    def _score_sentiment(self, text: str) -> float:
        """Simple keyword-based sentiment scoring (-1 to +1)."""
        bullish = ["surge", "rally", "gain", "high", "up", "rise", "bullish", "hawkish"]
        bearish = ["drop", "fall", "low", "down", "decline", "bearish", "dovish", "slump"]
        text_lower = text.lower()
        score = 0
        for w in bullish:
            if w in text_lower:
                score += 0.2
        for w in bearish:
            if w in text_lower:
                score -= 0.2
        return max(-1.0, min(1.0, score))
