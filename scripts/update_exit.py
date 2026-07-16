#!/usr/bin/env python3
"""
Catat hasil exit sinyal (TP hit / SL hit).
Usage: python update_exit.py <signal_id> <exit_price> <TP_HIT|SL_HIT|MANUAL_EXIT>
Contoh: python update_exit.py XAU-20250717-01 2350.50 TP_HIT
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from main import XAUUSDSystem, load_config

if len(sys.argv) < 3:
    print("Usage: python update_exit.py <signal_id> <exit_price> [reason]")
    print("  reason: TP_HIT | SL_HIT | MANUAL_EXIT (default: MANUAL_EXIT)")
    sys.exit(1)

signal_id = sys.argv[1]
exit_price = float(sys.argv[2])
reason = sys.argv[3] if len(sys.argv) > 3 else "MANUAL_EXIT"

config = load_config()
system = XAUUSDSystem(config)
result = system.update_exit(signal_id, exit_price, reason)

if result:
    print(f"✅ {signal_id} → {reason} @ {exit_price}")
else:
    print(f"❌ Gagal update {signal_id} — cek signal_id di trade_log.csv")
