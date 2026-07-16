#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════╗
║  XAUUSD SIGNAL SYSTEM v2.0                  ║
║  7-Layer | Adaptive Risk | Excellent Proof   ║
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
from layer5_risk.risk_engine import AdaptiveRiskEngine, MarketRegime, SessionAnalyzer
from layer6_validation.ai_validator import ExcellentProofValidator
from layer7_delivery.telegram_bot import TelegramDelivery
from layer7_delivery.tracking import PerformanceTracker, SignalStatus

load_dotenv()
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("main")

CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

def load_config():
    with open(CONFIG_PATH) as f:
        cfg = yaml.safe_load(f)
    for source, key_cfg in cfg.get("sources", {}).get("api_keys", {}).items():
        if key_cfg.startswith("${") and key_cfg.endswith("}"):
            cfg["sources"]["api_keys"][source] = os.getenv(key_cfg[2:-1], "")
    return cfg


class XAUUSDSystem:
    """7-Layer XAUUSD Signal System."""

    def __init__(self, config: dict):
        self.config = config
        self.symbol = config.get("symbol", "XAUUSD")
        self.mode = os.getenv("TRADE_MODE", "paper")

        # Layer 1-7
        self.data_ingestion = DataIngestionOrchestrator(config)
        self.technical_engine = MultiTimeframeEngine(config)
        self.fundamental_engine = FundamentalImpactEngine(config)
        self.signal_generator = SignalGenerator(config)
        self.risk_engine = AdaptiveRiskEngine(config)
        self.validator = ExcellentProofValidator(config)
        self.telegram = TelegramDelivery(config)
        self.tracker = PerformanceTracker(config)

        log.info(f"✅ XAUUSD v2.0 siap — {self.mode} mode")

    def run_scan(self):
        """Satu siklus scan lengkap."""
        log.info("=" * 55)
        log.info("🔍 SIGNAL SCAN DIMULAI")

        # ── Layer 1: Data ──
        data = self.data_ingestion.collect_all()
        if not data or "error" in data:
            log.error("❌ Data unavailable")
            return

        # ── Layer 2: Teknikal ──
        technical = self.technical_engine.analyze(data)
        if not technical:
            log.warning("⚠️ Technical analysis inconclusive")
            return

        # Inject market regime & session untuk risk engine
        regime = MarketRegime.detect(technical)
        session = SessionAnalyzer.analyze()
        technical["regime"] = regime["regime"]
        technical["regime_detail"] = regime
        technical["session_detail"] = session

        # ── Layer 3: Fundamental ──
        fundamental = self.fundamental_engine.analyze()

        # ── Layer 4: Generate sinyal ──
        candidate = self.signal_generator.generate(technical, fundamental)
        grade = candidate.get("grade", "SKIP")

        if grade == "SKIP":
            log.info(f"❌ Skip — score {candidate.get('composite_score', 0)} < threshold")
            return
        if grade == "HOLD":
            log.info(f"⏳ Hold — {candidate.get('reason', '')}")
            return

        # ── Layer 5: Adaptive Risk ──
        risk = self.risk_engine.calculate(candidate, technical)
        if risk.get("error"):
            log.warning(f"⚠️ Risk: {risk.get('error')}")
            return
        candidate.update(risk)

        # ── Layer 6: AI Validation ──
        # EXCELLENT PROOF → validasi dalam (3 checks)
        # STANDARD → validasi ringan
        if grade == "EXCELLENT_PROOF":
            log.info(f"🔥 Excellent Proof — running deep validation...")
            validation = self.validator.validate(candidate, technical)
            candidate["ai_decision"] = validation.get("decision", "REJECT")
            candidate["ai_reasoning"] = validation.get("reasoning", "")
            candidate["validation_score"] = validation.get("validation_score", 0)
            candidate["validation_time_ms"] = validation.get("validation_time_ms", 0)
            
            if validation.get("decision") not in ("APPROVE_BUY", "APPROVE_SELL"):
                log.info(f"🛑 Excellent Proof ditolak AI: {validation.get('reasoning', '')[:100]}")
                # Jangan langsung buang — kalau confidence MEDIUM, kirim dengan warning
                if validation.get("confidence") == "LOW":
                    return
                candidate["grade_label"] = "⚠️ EXCELLENT PROOF (CAUTION)"
        
        elif grade == "STANDARD":
            validation = self.validator.validate(candidate, technical)
            if validation.get("decision") not in ("APPROVE_BUY", "APPROVE_SELL"):
                log.info(f"⏳ Standard ditolak: {validation.get('reasoning', '')[:80]}")
                return

        # ── Layer 7a: Kirim ──
        self.telegram.send_signal(candidate)

        # ── Layer 7b: Tracking ──
        self.tracker.log_signal(candidate)

        log.info(f"✅ {candidate.get('grade_label', 'SINYAL')} | Score: {candidate.get('composite_score', 0)}/100 | R:R {candidate.get('rr', 0):.2f} | {candidate.get('signal_id', '')}")

    def run_weekly_report(self):
        report = self.tracker.weekly_report()
        self.telegram.send_report(report, "weekly")
        print(report)

    def run_monthly_report(self):
        report = self.tracker.monthly_report()
        self.telegram.send_report(report, "monthly")
        print(report)

    def update_exit(self, signal_id: str, exit_price: float, reason: str = "MANUAL_EXIT"):
        return self.tracker.update_exit(signal_id, exit_price, reason)

    def run_continuous(self):
        interval = self.config.get("schedule", {}).get("scan_interval_minutes", 15)
        log.info(f"🔄 Continuous — scan every {interval}min")
        while True:
            self.run_scan()
            time.sleep(interval * 60)


def main():
    print("╔═══════════════════════════════════════════╗")
    print("║   XAUUSD SIGNAL SYSTEM v2.0              ║")
    print("║   Adaptive Risk · Excellent Proof         ║")
    print("╚═══════════════════════════════════════════╝")

    config = load_config()
    system = XAUUSDSystem(config)

    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "--once":
            system.run_scan()
        elif cmd == "--weekly":
            system.run_weekly_report()
        elif cmd == "--monthly":
            system.run_monthly_report()
        elif cmd == "--exit" and len(sys.argv) >= 4:
            r = sys.argv[4] if len(sys.argv) > 4 else "MANUAL_EXIT"
            system.update_exit(sys.argv[2], float(sys.argv[3]), r)
        else:
            print("Usage: python main.py [--once|--weekly|--monthly|--exit]")
    else:
        system.run_continuous()


if __name__ == "__main__":
    main()
