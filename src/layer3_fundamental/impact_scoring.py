"""
Fundamental Impact Engine.
Combines economic calendar, news sentiment, and gold-specific catalysts.
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from .economic_calendar import EconomicCalendar
from .news_sentiment import NewsSentimentAnalyzer

log = logging.getLogger("impact_scoring")


class FundamentalImpactEngine:
    """Aggregates fundamental analysis and produces impact scores."""

    def __init__(self, config: dict):
        self.config = config
        self.calendar = EconomicCalendar(config)
        self.sentiment = NewsSentimentAnalyzer(config)

    def analyze(self) -> Dict[str, Any]:
        """Run complete fundamental analysis."""
        news_data = {
            "news_articles": [],
            "sentiment_score": 0.0,
            "economic_events": [],
            "top_headlines": [],
        }

        # In real mode, news_data comes from Layer 1's NewsCollector
        events = self.calendar.get_upcoming_events(days_ahead=7)
        next_high = self.calendar.get_next_high_impact()
        sentiment_result = self.sentiment.analyze(news_data.get("news_articles", []))

        # DXY correlation estimate (simulated)
        dxy_trend = "NEUTRAL"
        gold_dxy_correlation = -0.75  # typical inverse correlation

        return {
            "upcoming_events": events,
            "next_high_impact": next_high,
            "news_sentiment": sentiment_result,
            "dxy_trend": dxy_trend,
            "gold_dxy_correlation": gold_dxy_correlation,
            "risk_environment": "RISK_ON" if sentiment_result.get("overall_sentiment", 0) > 0 else "RISK_OFF",
            "geopolitical_risk": "LOW",  # Would be scored from news keywords
            "impact_score": self._calculate_impact_score(next_high, sentiment_result),
        }

    def _calculate_impact_score(self, next_event: Optional[Dict], sentiment: Dict) -> Dict:
        """Calculate overall fundamental impact score (0-100)."""
        score = 50  # neutral baseline

        if next_event:
            score += 15  # upcoming high impact event = higher uncertainty

        sent = sentiment.get("overall_sentiment", 0)
        score += sent * 20  # -20 to +20

        return {
            "score": max(0, min(100, int(score))),
            "bias": "BULLISH" if sent > 0.2 else ("BEARISH" if sent < -0.2 else "NEUTRAL"),
        }
