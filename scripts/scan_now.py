#!/usr/bin/env python3
"""One-shot market scan: runs analysis and prints signal candidates."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent / 'src'))

from main import XAUUSDSystem, load_config

config = load_config()
system = XAUUSDSystem(config)
system.run_scan()
