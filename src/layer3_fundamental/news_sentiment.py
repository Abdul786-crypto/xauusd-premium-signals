"""
News Sentiment Analysis.
Scores gold-related news using NLP techniques.
"""
import logging
from typing import List, Dict, Any

log = logging.getLogger("news_sentiment")


class NewsSentimentAnalyzer:
    """Analyzes sentiment of gold-related news."""

    def __init__(self, config: dict):
        self.config = config

    def analyze(self, articles: List[Dict]) -> Dict[str, Any]:
        """Analyze sentiment from news articles."""
        if not articles:
            return {"overall_sentiment": 0, "bullish_count": 0, "bearish_count": 0, "neutral_count": 0}

        sentiments = []
        for article in articles:
            sentiment = article.get("sentiment", 0)
            sentiments.append(sentiment)

        avg = sum(sentiments) / len(sentiments) if sentiments else 0

        return {
            "overall_sentiment": round(avg, 2),
            "signal": "BULLISH" if avg > 0.2 else ("BEARISH" if avg < -0.2 else "NEUTRAL"),
            "bullish_count": sum(1 for s in sentiments if s > 0.1),
            "bearish_count": sum(1 for s in sentiments if s < -0.1),
            "neutral_count": sum(1 for s in sentiments if -0.1 <= s <= 0.1),
            "total_articles": len(articles),
        }
