"""
Reporting module: Generates weekly/monthly performance reports.
"""
import logging
from typing import Dict, Any
from datetime import datetime, timedelta

log = logging.getLogger("reporting")


class ReportingEngine:
    """Generates periodic performance reports."""

    def generate_weekly_report(self, stats: Dict) -> str:
        """Generate a weekly performance summary."""
        now = datetime.now()
        week_start = now - timedelta(days=now.weekday())

        return f"""
╔══════════════════════════════════════╗
║  📊 XAUUSD WEEKLY PERFORMANCE       ║
║  {week_start.strftime('%d %b')} — {now.strftime('%d %b %Y')}         ║
╚══════════════════════════════════════╝

Signals This Week: {stats.get('total_signals', 0)}
Win Rate: Coming soon...
Avg R:R: Coming soon...

── Next Week ──
High Impact Events: Check calendar
Key Levels: Coming soon...
"""

    def generate_monthly_report(self, stats: Dict) -> str:
        """Generate a monthly performance report."""
        return f"""
📊 XAUUSD MONTHLY PERFORMANCE REPORT
{'=' * 40}
Total Signals: {stats.get('total_signals', 0)}

📈 Key Metrics (coming soon):
- Win Rate
- Average R:R
- Profit Factor
- Max Drawdown
- Sharpe Ratio
"""
