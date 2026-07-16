#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════╗
║  XAUUSD Premium Signal System — Main Entry  ║
║  Institutional-grade gold signal generator   ║
╚══════════════════════════════════════════════╝
"""
import os
import sys
import time
import yaml
import logging
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from layer1_data.data_ingestion import DataIngestionOrchestrator
from layer2_technical.multi_tf_engine import MultiTimeframeEngine
from layer3_fundamental.impact_scoring import FundamentalImpactEngine
from layer4_signal.signal_generator import SignalGenerator
from layer5_risk.risk_engine import RiskEngine
from layer6_validation.ai_validator import AIValidator
from layer7_delivery.telegram_bot import TelegramDelivery
from layer8_tracking.performance_tracker import PerformanceTracker

# ── Setup ─────────────────────────────────────
load_dotenv()
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("main")

# ── Load Config ─────────────────────────────
CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

def load_config():
    with open(CONFIG_PATH) as f:
        cfg = yaml.safe_load(f)
    # Inject env vars
    for source, key_cfg in cfg.get("sources", {}).get("api_keys", {}).items():
        if key_cfg.startswith("${") and key_cfg.endswith("}"):
            env_var = key_cfg[2:-1]
            cfg["sources"]["api_keys"][source] = os.getenv(env_var, "")
    return cfg


class XAUUSDSystem:
    """Main system orchestrator for XAUUSD Signal Generation."""

    def __init__(self, config: dict):
        self.config = config
        self.symbol = config.get("symbol", "XAUUSD")
        self.mode = os.getenv("TRADE_MODE", "paper")

        # Initialize all layers
        self.data_ingestion = DataIngestionOrchestrator(config)
        self.technical_engine = MultiTimeframeEngine(config)
        self.fundamental_engine = FundamentalImpactEngine(config)
        self.signal_generator = SignalGenerator(config)
        self.risk_engine = RiskEngine(config)
        self.ai_validator = AIValidator(config)
        self.telegram = TelegramDelivery(config)
        self.tracker = PerformanceTracker(config)

        log.info(f"✅ XAUUSD System initialized — Mode: {self.mode}")

    def run_scan(self):
        """Execute one full signal scan."""
        log.info("─" * 50)
        log.info("🔍 Starting signal scan...")

        # Layer 1: Get data
        data = self.data_ingestion.collect_all()
        if not data or "error" in data:
            log.error("❌ No data available from any source")
            return

        # Layer 2: Technical analysis
        technical = self.technical_engine.analyze(data)
        if not technical:
            log.warning("⚠️ Technical analysis inconclusive")
            return

        # Layer 3: Fundamental & news context
        fundamental = self.fundamental_engine.analyze()

        # Layer 4: Generate signal candidate
        candidate = self.signal_generator.generate(technical, fundamental)
        if not candidate or candidate.get("composite_score", 0) < self.config.get("confluence", {}).get("min_score", 75):
            log.info("⏳ No high-confidence signal this scan")
            self._log_skip(candidate)
            return

        # Layer 5: Calculate risk
        risk = self.risk_engine.calculate(candidate, data)
        candidate.update(risk)

        # Layer 6: AI Validation (if enabled)
        if self.config.get("ai_validation", {}).get("enabled", True):
            validation = self.ai_validator.validate(candidate)
            candidate["ai_decision"] = validation.get("decision", "REJECT")
            candidate["ai_reasoning"] = validation.get("reasoning", "")
            if validation.get("decision") not in ("APPROVE_BUY", "APPROVE_SELL"):
                log.info(f"🛑 Signal rejected by AI: {validation.get('reasoning', 'N/A')}")
                return

        # Layer 7: Send to Telegram
        self.telegram.send_signal(candidate)

        # Layer 8: Track it
        self.tracker.log_signal(candidate)

        log.info(f"✅ Signal sent! Score: {candidate.get('composite_score', 0)}/100 | R:R {candidate.get('rr', 0):.2f}")

    def _log_skip(self, candidate):
        if candidate:
            score = candidate.get("composite_score", 0)
            log.info(f"Score {score}/100 < threshold — skipping")

    def run_continuous(self):
        """Run continuous scan loop."""
        interval = self.config.get("schedule", {}).get("scan_interval_minutes", 15)
        log.info(f"🔄 Continuous mode — scanning every {interval} min")
        while True:
            self.run_scan()
            log.info(f"💤 Sleeping {interval} minutes...")
            time.sleep(interval * 60)


def main():
    print("╔═══════════════════════════════════════════════╗")
    print("║   XAUUSD PREMIUM SIGNAL SYSTEM v1.0          ║")
    print("╚═══════════════════════════════════════════════╝")
    
    config = load_config()
    system = XAUUSDSystem(config)

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        system.run_scan()
    else:
        system.run_continuous()


if __name__ == "__main__":
    main()
