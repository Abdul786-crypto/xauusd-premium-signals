# XAUUSD Premium Signal System 🥇

**Institutional-grade signal generator untuk XAUUSD (Gold) — dengan validasi AI-human loop, free data sources, news-aware, single TP/SL premium.**

## 📊 Arsitektur 8-Layer

```
LAYER 1: Data Ingestion    → Yahoo Finance, Alpha Vantage, GoldAPI, dll
LAYER 2: Technical Engine  → SMC, Classical, Market Profile, Multi-TF
LAYER 3: News & Fundamental → Economic Calendar, Sentiment, Impact Scoring
LAYER 4: Signal Generation → 5 Strategi + Confluence Engine (min score 75/100)
LAYER 5: Risk Management   → Single TP/SL, Fixed Fractional, Max 1.5% Risk
LAYER 6: AI Validation     → Human-AI Loop Validation sebelum sinyal dikirim
LAYER 7: Delivery          → Premium Telegram Format
LAYER 8: Performance       → Tracking, Metrics, Monthly Proof
```

## 🚀 Quick Install

```bash
# Clone repo
git clone https://github.com/Abdul786-crypto/xauusd-premium-signals.git
cd xauusd-premium-signals

# Install dependencies
chmod +x setup.sh
./setup.sh
```

## 🔧 Setup Config

Copy `.env.example` ke `.env` dan isi API keys:

```bash
cp .env.example .env
nano .env
```

### Required API Keys (Free Tier):
| Service | Sign Up | Keperluan |
|---|---|---|
| Alpha Vantage | [alphavantage.co](https://www.alphavantage.co/support/#api-key) | Harga XAUUSD |
| GoldAPI.io | [goldapi.io](https://www.goldapi.io/) | Spot Gold |
| NewsAPI | [newsapi.org](https://newsapi.org/) | Gold News |
| GNews | [gnews.io](https://gnews.io/) | News Alternatif |
| Telegram Bot | [@BotFather](https://t.me/BotFather) | Kirim Sinyal |

## 🏗️ Struktur Project

```
xauusd-premium-signals/
├── src/
│   ├── main.py                          # Entry point utama
│   ├── layer1_data/                     # Data Ingestion
│   │   ├── data_ingestion.py            # Orchestrator data
│   │   ├── yahoo_source.py              # Yahoo Finance connector
│   │   ├── alpha_vantage_source.py      # Alpha Vantage connector
│   │   ├── goldapi_source.py            # GoldAPI connector
│   │   └── news_sources.py              # News & Calendar scraper
│   ├── layer2_technical/                # Technical Analysis
│   │   ├── market_structure.py          # BOS/CHOCH detector
│   │   ├── smc_engine.py                # OB, FVG, Liquidity
│   │   ├── classical_indicators.py      # EMA, RSI, MACD, BB
│   │   ├── market_profile.py            # TPO, VAH/VAL, POC
│   │   └── multi_tf_engine.py           # Multi-TF confluence
│   ├── layer3_fundamental/              # Fundamental
│   │   ├── economic_calendar.py         # Calendar scraper
│   │   ├── news_sentiment.py            # NLP scoring
│   │   └── impact_scoring.py           # Surprise index
│   ├── layer4_signal/                   # Signal Generation
│   │   ├── strategies.py                # 5 strategy suite
│   │   ├── confluence_engine.py         # Composite scoring
│   │   └── signal_generator.py          # Final signal builder
│   ├── layer5_risk/                     # Risk Management
│   │   ├── risk_engine.py               # SL/TP/position calc
│   │   └── position_sizing.py           # Kelly/Fixed Fractional
│   ├── layer6_validation/              # AI Validation
│   │   └── ai_validator.py             # Human-AI loop prompt
│   ├── layer7_delivery/                 # Telegram Delivery
│   │   └── telegram_bot.py             # Premium format sender
│   └── layer8_tracking/                 # Performance
│       ├── performance_tracker.py       # Trade journal
│       └── reporting.py                 # Monthly stats
├── scripts/
│   ├── scan_now.py                      # One-shot scan
│   ├── daily_prep.py                    # Morning prep
│   └── weekly_report.py                 # Weekly summary
├── tests/
├── config.yaml                          # All configuration
├── .env.example                         # Template env
├── requirements.txt                     # Python deps
└── setup.sh                             # Auto-installer
```

## 🔄 Pipeline Aliran Data

```
Data Sources → L1 Data Ingestion → L2 Technical Engine ─┐
                                                          ├─→ L4 Signal Generator → L5 Risk → L6 AI Validation
News/Calendar → L3 Fundamental Engine ───────────────────┘                              │
                                                                                        ↓
                                                                              L7 Telegram Delivery
                                                                                        │
                                                                              L8 Performance Tracking
```

## 📈 Cara Penggunaan

### Real-time Mode (default):
```bash
python src/main.py
```
Menjalankan siklus scan setiap 15 menit, kirim sinyal ke Telegram.

### One-shot Scan:
```bash
python scripts/scan_now.py
```
Scan kondisi pasar saat ini dan tampilkan sinyal kandidat.

### Daily Prep:
```bash
python scripts/daily_prep.py
```
Generate level-level harian, kalender berita, dan bias.

## 📊 Scoring System

| Score Range | Kualitas | Action |
|---|---|---|
| 85-100 | 🔥 Premium | Sinyal siap kirim |
| 75-84 | ✅ Good | Validasi AI dulu |
| 60-74 | ⏳ Wait | Tunggu konfirmasi |
| <60 | ❌ Skip | Tidak ada sinyal |

## 📜 Lisensi

Proprietary — untuk penggunaan pribadi. Tidak untuk redistribusi komersial.

---

**Dibuat dengan 🥇 oleh Abdul786-crypto**
