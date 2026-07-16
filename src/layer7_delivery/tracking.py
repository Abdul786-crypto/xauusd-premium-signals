"""
Performance Tracker — Mencatat setiap sinyal, TP hit / SL hit,
dan menghasilkan laporan mingguan & bulanan dengan tanggal lengkap.
"""
import csv
import json
import logging
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional

log = logging.getLogger("tracking")


class SignalStatus:
    """Status constants for signal outcomes."""
    ACTIVE = "ACTIVE"
    TP_HIT = "TP_HIT"
    SL_HIT = "SL_HIT"
    CANCELLED = "CANCELLED"
    MANUAL_EXIT = "MANUAL_EXIT"


class PerformanceTracker:
    """Mencatat dan melacak performa semua sinyal."""

    def __init__(self, config: dict):
        data_dir = Path(__file__).parent.parent.parent / "data"
        data_dir.mkdir(exist_ok=True)
        
        self.log_file = data_dir / "trade_log.csv"
        self.journal_file = data_dir / "trade_journal.json"
        self.signals: List[Dict] = []
        
        # Inisialisasi CSV jika belum ada
        if not self.log_file.exists():
            with open(self.log_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "signal_id", "date", "direction", "entry", "stop_loss", "take_profit",
                    "rr_entry", "score", "session", "status", "exit_price", "exit_date",
                    "pnl_pips", "pnl_pct", "exit_reason", "mfe", "mae",
                ])
        
        # Load sinyal sebelumnya
        self._load_signals()

    # ── LOG SINYAL BARU ──────────────────────────────────
    def log_signal(self, signal: Dict) -> None:
        """Mencatat sinyal baru yang dikirim."""
        try:
            row = [
                signal.get("signal_id", ""),
                datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
                signal.get("direction", ""),
                signal.get("entry_price", ""),
                signal.get("stop_loss", ""),
                signal.get("take_profit", ""),
                signal.get("rr", ""),
                signal.get("composite_score", ""),
                signal.get("session", ""),
                SignalStatus.ACTIVE,
                "", "", "", "", "", "",
            ]
            with open(self.log_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(row)
            
            self.signals.append(signal)
            log.info(f"📝 Sinyal tercatat: {signal.get('signal_id')}")
        except Exception as e:
            log.error(f"Gagal mencatat sinyal: {e}")

    # ── UPDATE EXIT (TP/SL HIT) ──────────────────────────
    def update_exit(self, signal_id: str, exit_price: float, 
                    exit_reason: str = "MANUAL_EXIT") -> bool:
        """
        Mencatat hasil exit sinyal.
        
        Args:
            signal_id: ID sinyal (contoh: XAU-20250717-01)
            exit_price: Harga keluar
            exit_reason: TP_HIT / SL_HIT / MANUAL_EXIT / CANCELLED
        
        Returns:
            True jika berhasil update
        """
        try:
            rows = []
            updated = False
            with open(self.log_file, "r") as f:
                reader = csv.reader(f)
                headers = next(reader)
                
                # Cari kolom
                idx_status = headers.index("status")
                idx_exit_price = headers.index("exit_price")
                idx_exit_date = headers.index("exit_date")
                idx_pnl = headers.index("pnl_pips")
                idx_pnl_pct = headers.index("pnl_pct")
                idx_reason = headers.index("exit_reason")
                idx_entry = headers.index("entry")
                idx_sl = headers.index("stop_loss")
                idx_tp = headers.index("take_profit")
                
                for row in reader:
                    if row[0] == signal_id and row[idx_status] == SignalStatus.ACTIVE:
                        entry = float(row[idx_entry]) if row[idx_entry] else 0
                        sl = float(row[idx_sl]) if row[idx_sl] else 0
                        tp = float(row[idx_tp]) if row[idx_tp] else 0
                        
                        # Hitung P&L
                        is_buy = "BUY" in row[2] or "BULLISH" in row[2]
                        if exit_reason == SignalStatus.TP_HIT:
                            pnl_pips = (tp - entry) * 10 if is_buy else (entry - tp) * 10
                            pnl_pct = abs(tp - entry) / entry * 100 * (1 if is_buy else -1)
                        elif exit_reason == SignalStatus.SL_HIT:
                            pnl_pips = (sl - entry) * 10 if not is_buy else (entry - sl) * 10
                            pnl_pct = -abs(entry - sl) / entry * 100
                        else:
                            pnl_pips = (exit_price - entry) * 10 if is_buy else (entry - exit_price) * 10
                            pnl_pct = (exit_price - entry) / entry * 100 if is_buy else (entry - exit_price) / entry * 100
                        
                        row[idx_status] = exit_reason
                        row[idx_exit_price] = str(round(exit_price, 2))
                        row[idx_exit_date] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
                        row[idx_pnl] = f"{pnl_pips:.1f}"
                        row[idx_pnl_pct] = f"{pnl_pct:.2f}%"
                        row[idx_reason] = exit_reason
                        updated = True
                    
                    rows.append(row)
            
            if updated:
                with open(self.log_file, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    writer.writerows(rows)
                log.info(f"🏁 {signal_id} → {exit_reason} @ {exit_price} | PnL: {pnl_pips:.1f} pips")
                return True
            else:
                log.warning(f"⚠️ Sinyal {signal_id} tidak ditemukan atau sudah di-exit")
                return False
                
        except Exception as e:
            log.error(f"Gagal update exit: {e}")
            return False

    # ── STATISTIK ────────────────────────────────────────
    def get_stats(self, period_days: Optional[int] = None) -> Dict[str, Any]:
        """Hitung statistik performa."""
        rows = self._read_csv()
        if not rows:
            return {"total": 0, "message": "Belum ada sinyal"}
        
        # Filter periode
        if period_days:
            cutoff = (datetime.utcnow() - timedelta(days=period_days)).strftime("%Y-%m-%d")
            rows = [r for r in rows if r["date"] >= cutoff]
        
        total = len(rows)
        wins = sum(1 for r in rows if r["status"] == SignalStatus.TP_HIT)
        losses = sum(1 for r in rows if r["status"] == SignalStatus.SL_HIT)
        active = sum(1 for r in rows if r["status"] == SignalStatus.ACTIVE)
        
        # Total pips
        total_pips = 0
        for r in rows:
            try:
                total_pips += float(r["pnl_pips"]) if r["pnl_pips"] else 0
            except:
                pass
        
        return {
            "total": total,
            "wins": wins,
            "losses": losses,
            "active": active,
            "win_rate": round(wins / (wins + losses) * 100, 1) if (wins + losses) > 0 else 0,
            "total_pips": round(total_pips, 1),
            "avg_pips_per_trade": round(total_pips / total, 1) if total > 0 else 0,
            "period_days": period_days or "all",
        }

    # ── LAPORAN MINGGUAN ─────────────────────────────────
    def weekly_report(self) -> str:
        """Generate laporan mingguan dengan tanggal lengkap."""
        now = datetime.utcnow()
        # Cari hari Senin minggu ini
        days_since_monday = now.weekday()
        monday = now - timedelta(days=days_since_monday)
        sunday = monday + timedelta(days=6)
        
        stats = self.get_stats(period_days=7)
        rows = self._read_csv()
        
        # Filter minggu ini
        week_start = monday.strftime("%Y-%m-%d")
        week_end = sunday.strftime("%Y-%m-%d")
        week_rows = [r for r in rows if r["date"] >= week_start] if rows else []
        
        report = f"""
╔═══════════════════════════════════════════════╗
║  📊 XAUUSD — LAPORAN MINGGUAN                ║
║  {monday.strftime('%d %B %Y')} — {sunday.strftime('%d %B %Y')}         ║
╚═══════════════════════════════════════════════╝

📈 RINGKASAN PERFORMA:
   Total Sinyal      : {stats.get('total', 0)}
   Menang (TP Hit)   : {stats.get('wins', 0)}
   Kalah (SL Hit)    : {stats.get('losses', 0)}
   Aktif             : {stats.get('active', 0)}
   Win Rate          : {stats.get('win_rate', 0)}%
   Total Pips        : {stats.get('total_pips', 0):.1f} pips
   Rata-rata/Trade   : {stats.get('avg_pips_per_trade', 0):.1f} pips

📋 DAFTAR SINYAL MINGGU INI:
"""
        if week_rows:
            for r in week_rows:
                status_emoji = {"TP_HIT": "✅", "SL_HIT": "❌", "ACTIVE": "⏳", "CANCELLED": "🚫", "MANUAL_EXIT": "🔚"}
                emoji = status_emoji.get(r["status"], "❓")
                report += f"   {emoji} {r['signal_id']} | {r['direction']} | Entry: {r['entry']} | PnL: {r['pnl_pips']} pips\n"
        else:
            report += "   (Belum ada sinyal minggu ini)\n"
        
        report += f"""
📅 MINGGU DEPAN:
   Periode: {(monday + timedelta(days=7)).strftime('%d %B %Y')} — {(sunday + timedelta(days=7)).strftime('%d %B %Y')}
   
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Laporan dibuat: {now.strftime('%d %B %Y %H:%M UTC')}
"""
        return report

    # ── LAPORAN BULANAN ─────────────────────────────────
    def monthly_report(self) -> str:
        """Generate laporan bulanan dengan tanggal lengkap."""
        now = datetime.utcnow()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Akhir bulan
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1) - timedelta(seconds=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1) - timedelta(seconds=1)
        
        stats = self.get_stats(period_days=30)
        rows = self._read_csv()
        
        # Filter bulan ini
        month_str = now.strftime("%Y-%m")
        month_rows = [r for r in rows if r["date"].startswith(month_str)] if rows else []
        
        # Performa per minggu dalam bulan
        weekly_breakdown = {}
        for r in month_rows:
            try:
                d = datetime.strptime(r["date"][:10], "%Y-%m-%d")
                week_num = (d.day - 1) // 7 + 1
                if week_num not in weekly_breakdown:
                    weekly_breakdown[week_num] = {"wins": 0, "losses": 0, "total": 0, "pips": 0}
                weekly_breakdown[week_num]["total"] += 1
                weekly_breakdown[week_num]["pips"] += float(r["pnl_pips"]) if r["pnl_pips"] else 0
                if r["status"] == SignalStatus.TP_HIT:
                    weekly_breakdown[week_num]["wins"] += 1
                elif r["status"] == SignalStatus.SL_HIT:
                    weekly_breakdown[week_num]["losses"] += 1
            except:
                pass
        
        report = f"""
╔═══════════════════════════════════════════════╗
║  📊 XAUUSD — LAPORAN BULANAN                 ║
║  {month_start.strftime('%B %Y')}                                    ║
╚═══════════════════════════════════════════════╝

📈 PERFORMANCE BULAN INI:
   Periode          : {month_start.strftime('%d %B %Y')} — {month_end.strftime('%d %B %Y')}
   Total Sinyal     : {stats.get('total', 0)}
   ✅ TP Hit        : {stats.get('wins', 0)}
   ❌ SL Hit        : {stats.get('losses', 0)}
   ⏳ Aktif         : {stats.get('active', 0)}
   ─────────────────────────
   Win Rate         : {stats.get('win_rate', 0)}%
   Total Pips       : {stats.get('total_pips', 0):.1f}
   Rata-rata/Trade  : {stats.get('avg_pips_per_trade', 0):.1f} pips

📆 RINCIAN PER MINGGU:
"""
        for wk in sorted(weekly_breakdown.keys()):
            w = weekly_breakdown[wk]
            wr = round(w["wins"] / (w["wins"] + w["losses"]) * 100, 1) if (w["wins"] + w["losses"]) > 0 else 0
            report += f"   Minggu ke-{wk}: {w['total']} sinyal | {w['wins']}W/{w['losses']}L | WR {wr}% | {w['pips']:+.1f} pips\n"
        
        if not weekly_breakdown:
            report += "   (Belum ada data bulan ini)\n"
        
        # Best & Worst trade
        if month_rows:
            best = max(month_rows, key=lambda r: float(r["pnl_pips"]) if r["pnl_pips"] else 0)
            worst = min(month_rows, key=lambda r: float(r["pnl_pips"]) if r["pnl_pips"] else 0)
            report += f"""
🏆 TRADE TERBAIK: {best['signal_id']} | +{best['pnl_pips']} pips ({best['direction']})
📉 TRADE TERBURUK: {worst['signal_id']} | {worst['pnl_pips']} pips ({worst['direction']})
"""
        
        report += f"""
📋 DAFTAR SINYAL:
"""
        for r in month_rows:
            emoji = {"TP_HIT": "✅", "SL_HIT": "❌", "ACTIVE": "⏳", "CANCELLED": "🚫", "MANUAL_EXIT": "🔚"}
            report += f"   {emoji.get(r['status'], '❓')} {r['signal_id']} | {r['direction']:12s} | Entry:{r['entry']:>8s} | PnL:{r['pnl_pips']:>8s} | {r['exit_reason'] or 'ACTIVE'}\n"
        
        report += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Laporan dibuat: {now.strftime('%d %B %Y %H:%M UTC')}
"""
        return report

    # ── EXPORT CSV ───────────────────────────────────────
    def export_csv(self, filepath: Optional[str] = None) -> str:
        """Export trade log ke file CSV."""
        if not filepath:
            filepath = f"data/export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path = Path(__file__).parent.parent.parent / filepath
        path.parent.mkdir(exist_ok=True)
        
        with open(self.log_file, "r") as src, open(path, "w") as dst:
            dst.write(src.read())
        
        log.info(f"📤 Export ke {path}")
        return str(path)

    # ── INTERNAL ─────────────────────────────────────────
    def _read_csv(self) -> List[Dict]:
        """Baca CSV sebagai list of dicts."""
        try:
            rows = []
            with open(self.log_file, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rows.append(row)
            return rows
        except:
            return []

    def _load_signals(self) -> None:
        """Load sinyal dari CSV ke memory."""
        rows = self._read_csv()
        for r in rows:
            self.signals.append(r)
