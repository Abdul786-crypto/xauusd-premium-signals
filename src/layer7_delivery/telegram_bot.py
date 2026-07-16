"""
Layer 7a — Telegram Delivery
Mengirim sinyal + laporan ke channel Telegram.
Format: Excellent Proof / Standard dengan detail lengkap.
"""
import logging
from typing import Dict, Any
from datetime import datetime

log = logging.getLogger("telegram")

GRADE_EMOJI = {
    "EXCELLENT_PROOF": "🔥",
    "STANDARD": "✅",
    "HOLD": "⏳",
    "SKIP": "❌",
}

class TelegramDelivery:
    """Kirim sinyal dan laporan ke Telegram."""

    def __init__(self, config: dict):
        cfg = config.get("telegram", {})
        self.bot_token = cfg.get("bot_token", "")
        self.channel_id = cfg.get("channel_id", "@xauusd_signals")
        self.enabled = bool(self.bot_token)

    def send_signal(self, signal: Dict) -> bool:
        if not self.enabled:
            print(self._format_signal(signal))
            return False

        try:
            import requests
            msg = self._format_signal(signal)
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            resp = requests.post(url, json={
                "chat_id": self.channel_id, "text": msg,
                "parse_mode": "HTML", "disable_web_page_preview": True,
            }, timeout=10)
            if resp.status_code == 200:
                log.info(f"📨 Terkirim: {signal.get('signal_id')}")
                return True
            log.error(f"Telegram error: {resp.text}")
            return False
        except Exception as e:
            log.error(f"Telegram gagal: {e}")
            return False

    def send_report(self, report: str, report_type: str = "weekly") -> bool:
        if not self.enabled:
            print(report)
            return False
        try:
            import requests
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            resp = requests.post(url, json={
                "chat_id": self.channel_id, "text": report,
            }, timeout=10)
            return resp.status_code == 200
        except:
            return False

    def _format_signal(self, s: Dict) -> str:
        grade = s.get("grade", "STANDARD")
        grade_emoji = GRADE_EMOJI.get(grade, "📊")
        grade_label = s.get("grade_label", grade)
        
        direction = s.get("direction", "WAIT")
        entry = s.get("entry_price", 0)
        sl = s.get("stop_loss", 0)
        tp = s.get("take_profit", 0)
        rr = s.get("rr", 0)
        score = s.get("composite_score", 0)
        sid = s.get("signal_id", "N/A")
        etype = s.get("entry_type", "LIMIT")
        session = s.get("session", "N/A")
        details = s.get("strategy_details", [])
        regime = s.get("market_regime", "N/A")
        rr_quality = s.get("rr_quality", "N/A")
        risk_assess = s.get("risk_assessment", "N/A")
        ai_decision = s.get("ai_decision", "")
        ai_reason = s.get("ai_reasoning", "")

        dir_emoji = "🟢" if "BUY" in direction else "🔴"
        dir_text = "BUY" if "BUY" in direction else "SELL"
        sl_pips = abs(entry - sl) * 10 if entry and sl else 0
        tp_pips = abs(tp - entry) * 10 if entry and tp else 0
        risk_pct = s.get("risk_pct", 1.5)

        msg = f"""
━━━━━━━━━━━━━━━━━━━━━━
{grade_emoji} {grade_label}
{dir_emoji} XAUUSD SIGNAL #{sid}
━━━━━━━━━━━━━━━━━━━━━━
📊 DIRECTION: {dir_text} {etype}
💰 ENTRY: {entry}
🛑 SL: {sl} ({sl_pips:.1f} pips | {risk_pct}% Risk)
🎯 TP: {tp} ({tp_pips:.1f} pips | R:R 1:{rr:.2f})
📈 RISK: {risk_pct}% | Assessment: {risk_assess}

📊 SCORE: {score}/100 | R:R Quality: {rr_quality}
"""
        for d in (details or [])[:5]:
            msg += f"├─ {d}\n"

        msg += f"""
📊 REGIME: {regime} | SESSION: {session}
"""
        if ai_decision:
            msg += f"\n🤖 AI: {ai_decision} | {ai_reason[:100]}\n"

        msg += f"""
⏳ VALIDITY: 4 Hours
━━━━━━━━━━━━━━━━━━━━━━
#XAUUSD #Gold #{grade.replace('_PROOF','').replace('_','')}
"""
        return msg
