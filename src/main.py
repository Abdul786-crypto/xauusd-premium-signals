#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════╗
║  XAUUSD Premium Signal System — v1.0        ║
║  7-Layer institutional-grade gold signal     ║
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
from layer7_delivery.tracking import PerformanceTracker, SignalStatus

# ── Setup ─────────────────────────────────────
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
            env_var = key_cfg[2:-1]
            cfg["sources"]["api_keys"][source] = os.getenv(env_var, "")
    return cfg


class XAUUSDSystem:
    """7-Layer XAUUSD Signal Generator."""

    def __init__(self, config: dict):
        self.config = config
        self.symbol = config.get("symbol", "XAUUSD")
        self.mode = os.getenv("TRADE_MODE", "paper")

        # 7 Layers
        self.data_ingestion = DataIngestionOrchestrator(config)          # Layer 1
        self.technical_engine = MultiTimeframeEngine(config)             # Layer 2
        self.fundamental_engine = FundamentalImpactEngine(config)        # Layer 3
        self.signal_generator = SignalGenerator(config)                  # Layer 4
        self.risk_engine = RiskEngine(config)                            # Layer 5
        self.ai_validator = AIValidator(config)                          # Layer 6
        self.telegram = TelegramDelivery(config)                         # Layer 7a
        self.tracker = PerformanceTracker(config)                        # Layer 7b

        log.info(f"✅ XAUUSD System siap — Mode: {self.mode} | 7 Layer")

    def run_scan(self):
        """Satu siklus scan lengkap."""
        log.info("─" * 50)
        log.info("🔍 Memulai scan sinyal...")

        # Layer 1: Ambil data
        data = self.data_ingestion.collect_all()
        if not data or "error" in data:
            log.error("❌ Tidak ada data dari semua sumber")
            return

        # Layer 2: Analisis teknikal
        technical = self.technical_engine.analyze(data)
        if not technical:
            log.warning("⚠️ Analisis teknikal tidak konklusif")
            return

        # Layer 3: Fundamental & news
        fundamental = self.fundamental_engine.analyze()

        # Layer 4: Generate kandidat sinyal
        candidate = self.signal_generator.generate(technical, fundamental)
        if not candidate or candidate.get("composite_score", 0) < self.config.get("confluence", {}).get("min_score", 75):
            log.info(f"⏳ Skor {candidate.get('composite_score', 0)}/100 < threshold — skip")
            return

        # Layer 5: Hitung risiko (SL/TP/R:R)
        risk = self.risk_engine.calculate(candidate, data)
        if risk.get("error"):
            log.warning(f"⚠️ Risiko tidak valid: {risk.get('error')}")
            return
        candidate.update(risk)

        # Layer 6: Validasi AI
        if self.config.get("ai_validation", {}).get("enabled", True):
            validation = self.ai_validator.validate(candidate)
            candidate["ai_decision"] = validation.get("decision", "REJECT")
            candidate["ai_reasoning"] = validation.get("reasoning", "")
            if validation.get("decision") not in ("APPROVE_BUY", "APPROVE_SELL"):
                log.info(f"🛑 Ditolak AI: {validation.get('reasoning', '')}")
                return

        # Layer 7a: Kirim ke Telegram
        self.telegram.send_signal(candidate)

        # Layer 7b: Catat ke tracking
        self.tracker.log_signal(candidate)

        log.info(f"✅ Sinyal terkirim! Score: {candidate.get('composite_score', 0)}/100 | R:R {candidate.get('rr', 0):.2f}")

    def run_weekly_report(self):
        """Generate dan kirim laporan mingguan."""
        log.info("📊 Generate laporan mingguan...")
        report = self.tracker.weekly_report()
        self.telegram.send_report(report, "weekly")
        print(report)

    def run_monthly_report(self):
        """Generate dan kirim laporan bulanan."""
        log.info("📊 Generate laporan bulanan...")
        report = self.tracker.monthly_report()
        self.telegram.send_report(report, "monthly")
        print(report)

    def update_exit(self, signal_id: str, exit_price: float, reason: str = "MANUAL_EXIT"):
        """Update exit sinyal (TP hit / SL hit)."""
        result = self.tracker.update_exit(signal_id, exit_price, reason)
        if result:
            log.info(f"✅ Exit dicatat: {signal_id} → {reason}")
        return result

    def run_continuous(self):
        """Mode kontinu — scan tiap X menit."""
        interval = self.config.get("schedule", {}).get("scan_interval_minutes", 15)
        log.info(f"🔄 Mode kontinu — scanning tiap {interval} menit")
        while True:
            self.run_scan()
            log.info(f"💤 Tidur {interval} menit...")
            time.sleep(interval * 60)


def main():
    print("╔═══════════════════════════════════════════╗")
    print("║   XAUUSD PREMIUM SIGNAL SYSTEM v1.0      ║")
    print("║   7-Layer Architecture                    ║")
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
            system.update_exit(sys.argv[2], float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "MANUAL_EXIT")
        else:
            print(f"Usage: python main.py [--once|--weekly|--monthly|--exit <id> <price> <reason>]")
    else:
        system.run_continuous()


if __name__ == "__main__":
    main()
