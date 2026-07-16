"""
Performance Tracking: Log signals, track win/loss, generate reports.
"""
import logging
import csv
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

log = logging.getLogger("performance_tracker")


class PerformanceTracker:
    """Tracks all signals and generates performance reports."""

    def __init__(self, config: dict):
        cfg = config.get("tracking", {})
        data_dir = Path(__file__).parent.parent.parent / "data"
        data_dir.mkdir(exist_ok=True)
        self.log_file = data_dir / cfg.get("log_file", "trade_log.csv")
        self.signals_log = []

        # Initialize CSV with headers if new
        if not self.log_file.exists():
            with open(self.log_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "signal_id", "timestamp", "direction", "entry", "sl", "tp",
                    "rr", "score", "session", "status", "exit_price", "exit_time",
                    "pnl", "pnl_pct", "mfe", "mae",
                ])

    def log_signal(self, signal: Dict) -> None:
        """Log a sent signal to CSV."""
        try:
            with open(self.log_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    signal.get("signal_id", ""),
                    signal.get("timestamp", ""),
                    signal.get("direction", ""),
                    signal.get("entry_price", ""),
                    signal.get("stop_loss", ""),
                    signal.get("take_profit", ""),
                    signal.get("rr", ""),
                    signal.get("composite_score", ""),
                    signal.get("session", ""),
                    "ACTIVE",
                    "", "", "", "", "",
                ])
            self.signals_log.append(signal)
            log.info(f"📝 Signal logged: {signal.get('signal_id')}")
        except Exception as e:
            log.error(f"Failed to log signal: {e}")

    def update_exit(self, signal_id: str, exit_price: float, exit_time: str = "") -> None:
        """Update a signal with exit data."""
        # In production, this would update the CSV row
        log.info(f"🏁 Signal {signal_id} closed at {exit_price}")

    def get_stats(self) -> Dict[str, Any]:
        """Generate performance statistics."""
        total = len(self.signals_log)
        if total == 0:
            return {"total_signals": 0}

        return {
            "total_signals": total,
            "active_signals": total,
            "period": "All time",
        }
