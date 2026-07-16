#!/usr/bin/env python3
"""Generate and output weekly performance report."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent / 'src'))

from layer8_tracking.performance_tracker import PerformanceTracker
from layer8_tracking.reporting import ReportingEngine
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent))

import yaml
from pathlib import Path

config_path = Path(__file__).parent.parent / 'config.yaml'
with open(config_path) as f:
    config = yaml.safe_load(f)

tracker = PerformanceTracker(config)
reporter = ReportingEngine()

stats = tracker.get_stats()
report = reporter.generate_weekly_report(stats)
print(report)
