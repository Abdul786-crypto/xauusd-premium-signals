# XAUUSD Premium Signal System 🥇

**7-Layer institutional-grade signal generator untuk XAUUSD (Gold) — validasi AI-human loop, free data sources, news-aware, single TP/SL premium.**

## 📊 Arsitektur 7-Layer

```
Layer 1: Data Ingestion    → Yahoo Finance, Alpha Vantage, GoldAPI, News
Layer 2: Technical Engine  → SMC, Classical Indicators, Market Profile, Multi-TF
Layer 3: Fundamental       → Economic Calendar, Sentiment Analysis, Impact Scoring
Layer 4: Signal Generation → 5 Strategi + Confluence Engine (min score 75/100)
Layer 5: Risk Management   → Single TP/SL, Fixed Fractional, Max 1.5% Risk
Layer 6: AI Validation     → Human-AI Loop — validasi sebelum sinyal dikirim
Layer 7: Delivery & Track  → Telegram Premium + Performance Tracker + Laporan
```

## 🚀 Quick Install

```bash
git clone https://github.com/Abdul786-crypto/xauusd-premium-signals.git
cd xauusd-premium-signals
./setup.sh
cp .env.example .env
# Isi API keys di .env
python src/main.py --once
```

## 📋 Perintah

| Perintah | Fungsi |
|---|---|
| `python main.py` | Mode kontinu (scan tiap 15 menit) |
| `python main.py --once` | Scan satu kali |
| `python main.py --weekly` | Generate laporan mingguan |
| `python main.py --monthly` | Generate laporan bulanan |
| `python main.py --exit <id> <price> <reason>` | Catat TP hit / SL hit |

### Mencatat TP/SL Hit
```bash
# Contoh: sinyal XAU-20250717-01 kena TP di 2367.80
python scripts/update_exit.py XAU-20250717-01 2367.80 TP_HIT

# Contoh: sinyal kena SL
python scripts/update_exit.py XAU-20250717-01 2338.20 SL_HIT
```

## 📊 Laporan Performa

### Mingguan (tiap hari Senin)
```
╔═══════════════════════════════════════════╗
║  📊 XAUUSD — LAPORAN MINGGUAN            ║
║  14 July 2026 — 20 July 2026             ║
╚═══════════════════════════════════════════╝
📈 RINGKASAN:
   Total Sinyal      : 12
   ✅ TP Hit         : 8
   ❌ SL Hit         : 3
   Win Rate          : 72.7%
   Total Pips        : +245.3 pips
```

### Bulanan (tiap tanggal 1)
```
╔═══════════════════════════════════════════╗
║  📊 XAUUSD — LAPORAN BULANAN             ║
║  July 2026                               ║
╚═══════════════════════════════════════════╝
📆 RINCIAN PER MINGGU:
   Minggu 1: 10 sinyal | 7W/2L | WR 77.8% | +180.2 pips
   Minggu 2: 8 sinyal | 5W/3L | WR 62.5% | +95.1 pips
   
🏆 TERBAIK: XAU-20260714-03 | +85.3 pips
📉 TERBURUK: XAU-20260716-07 | -62.1 pips
```

## 🏗️ Struktur Project (7 Layer)

```
xauusd-premium-signals/
├── src/
│   ├── main.py                  ← Entry point
│   ├── layer1_data/             ← Data Ingestion
│   ├── layer2_technical/        ← SMC + Classical + Market Profile
│   ├── layer3_fundamental/      ← Calendar + Sentiment
│   ├── layer4_signal/           ← 5 Strategi + Confluence
│   ├── layer5_risk/             ← SL/TP/Position Sizing
│   ├── layer6_validation/       ← AI Validation Loop
│   └── layer7_delivery/         ← Telegram + Tracking + Laporan
├── scripts/
│   ├── scan_now.py              ← Scan satu kali
│   ├── daily_prep.py            ← Persiapan harian
│   ├── weekly_report.py         ← Laporan mingguan
│   ├── monthly_report.py        ← Laporan bulanan
│   └── update_exit.py           ← Catat TP/SL hit
├── config.yaml                  ← Semua konfigurasi
├── setup.sh                     ← Auto-installer
└── requirements.txt             ← Python dependencies
```

## 📈 Scoring System

| Score | Kualitas | Action |
|---|---|---|
| 85-100 | 🔥 Premium | Sinyal langsung kirim |
| 75-84 | ✅ Good | Validasi AI dulu |
| 60-74 | ⏳ Wait | Tunggu konfirmasi |
| <60 | ❌ Skip | Tidak ada sinyal |

## 🛡️ Risk Management

- **Max Risk:** 1.5% per trade
- **Max Concurrent:** 3 trades
- **Min R:R:** 1:2.5
- **Default R:R:** 1:3.0
- **Single SL:** Beyond structure level + ATR buffer
- **Single TP:** Next major structure level

## 🔧 Konfigurasi

Semua parameter bisa diatur di `config.yaml`. API keys di `.env`.

---

**Dibuat dengan 🥇 oleh Abdul786-crypto**
