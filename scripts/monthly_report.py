#!/usr/bin/env python3
"""Generate laporan bulanan."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from main import XAUUSDSystem, load_config

config = load_config()
system = XAUUSDSystem(config)
system.run_monthly_report()
