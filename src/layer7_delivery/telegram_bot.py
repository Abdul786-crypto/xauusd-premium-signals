"""
Telegram Delivery — Mengirim sinyal premium ke Telegram channel.
"""
import logging
from typing import Dict, Any
from datetime import datetime

log = logging.getLogger("telegram")


class TelegramDelivery:
    """Format premium + kirim ke Telegram."""

    def __init__(self, config: dict):
        cfg = config.get("telegram", {})
        self.bot_token = cfg.get("bot_token", "")
        self.channel_id = cfg.get("channel_id", "@xauusd_premium_signals")
        self.format = cfg.get("format", "premium")
        self.enabled = bool(self.bot_token)

    def send_signal(self, signal: Dict) -> bool:
        """Kirim sinyal ke channel Telegram."""
        if not self.enabled:
            log.info("📋 Telegram disabled — signal dicetak:")
            print(self._format_signal(signal))
            return False

        try:
            import requests
            message = self._format_signal(signal)
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"

            resp = requests.post(url, json={
                "chat_id": self.channel_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }, timeout=10)

            if resp.status_code == 200:
                log.info(f"📨 Sinyal terkirim: {signal.get('signal_id', 'N/A')}")
                return True
            else:
                log.error(f"❌ Telegram error: {resp.text}")
                return False

        except Exception as e:
            log.error(f"❌ Telegram gagal: {e}")
            return False

    def send_report(self, report: str, report_type: str = "weekly") -> bool:
        """Kirim laporan performa ke Telegram."""
        if not self.enabled:
            print(report)
            return False
        
        try:
            import requests
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            resp = requests.post(url, json={
                "chat_id": self.channel_id,
                "text": report,
                "parse_mode": "HTML",
            }, timeout=10)
            if resp.status_code == 200:
                log.info(f"📊 Laporan {report_type} terkirim")
                return True
            return False
        except Exception as e:
            log.error(f"Gagal kirim laporan: {e}")
            return False

    def _format_signal(self, signal: Dict) -> str:
        """Format premium signal."""
        direction = signal.get("direction", "WAIT")
        entry = signal.get("entry_price", 0)
        sl = signal.get("stop_loss", 0)
        tp = signal.get("take_profit", 0)
        rr = signal.get("rr", 0)
        score = signal.get("composite_score", 0)
        signal_id = signal.get("signal_id", "N/A")
        entry_type = signal.get("entry_type", "LIMIT")
        session = signal.get("session", "N/A")
        details = signal.get("strategy_details", [])

        dir_emoji = "🟢" if "BUY" in direction else "🔴"
        dir_text = "BUY" if "BUY" in direction else "SELL"
        sl_pips = abs(entry - sl) * 10 if entry and sl else 0
        tp_pips = abs(tp - entry) * 10 if entry and tp else 0
        risk_str = f"{signal.get('risk_pct', 1.5)}%"

        msg = f"""
━━━━━━━━━━━━━━━━━━━━━━
{dir_emoji} XAUUSD SIGNAL #{signal_id}
━━━━━━━━━━━━━━━━━━━━━━
📊 DIRECTION: {dir_text} {entry_type}
💰 ENTRY: {entry}
🛑 SL: {sl} ({sl_pips:.1f} pips | {risk_str} Risk)
🎯 TP: {tp} ({tp_pips:.1f} pips | R:R 1:{rr:.2f})
📈 RISK: {risk_str}

📊 CONFLUENCE SCORE: {score}/100
"""
        for d in details:
            msg += f"├─ {d}\n"

        msg += f"""
⏰ SESSION: {session}
━━━━━━━━━━━━━━━━━━━━━━
#XAUUSD #Gold #TradingSignals #SMC
"""
        return msg
