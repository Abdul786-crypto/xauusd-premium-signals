#!/usr/bin/env python3
"""Daily preparation: levels, news calendar, session bias."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent / 'src'))

from main import XAUUSDSystem, load_config
from datetime import datetime

config = load_config()
system = XAUUSDSystem(config)

print("╔══════════════════════════════════════╗")
print("║  XAUUSD DAILY PREP                  ║")
print(f"║  {datetime.now().strftime('%d %b %Y %H:%M UTC')}          ║")
print("╚══════════════════════════════════════╝")
print()

# Run scan
data = system.data_ingestion.collect_all()
if data:
    technical = system.technical_engine.analyze(data)
    fundamental = system.fundamental_engine.analyze()
    
    print(f"📊 Current Price: ${data.get('current_price', 'N/A')}")
    print(f"📈 Trend: {technical.get('dominant_trend', 'NEUTRAL')}")
    print()
    print("📰 Next Events:")
    for ev in fundamental.get("upcoming_events", []):
        print(f"   {ev.get('date')} {ev.get('event')} ({ev.get('impact')})")
    
    if fundamental.get("next_high_impact"):
        print(f"⚠️  Next HIGH Impact: {fundamental['next_high_impact']['event']}")
    
    print()
    print("✅ Daily prep complete")
else:
    print("❌ No data available")
