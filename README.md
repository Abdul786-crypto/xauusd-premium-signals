# 🔥 XAUUSD SIGNAL SYSTEM v2.0

**7-Layer institutional-grade signal generator untuk XAUUSD (Gold).**  
Adaptive Risk Engine · Excellent Proof Validation · R:R Superior

---

## 📊 Arsitektur 7-Layer

```
Layer 1: Data              → Yahoo Finance, Alpha Vantage, GoldAPI, News
Layer 2: Technical         → SMC, Classical, Market Profile, Multi-TF
Layer 3: Fundamental       → Calendar, Sentiment, Impact Scoring
Layer 4: Signal Generation → 5 Strategi + Confluence Engine
Layer 5: Adaptive Risk     → SL/TP/R:R dinamis sesuai konteks pasar 🧠
Layer 6: Validation        → 🔥 Excellent Proof (dalam & cepat)
Layer 7: Delivery & Track  → Telegram + Tracking TP/SL + Laporan
```

---

## 🔥 EXCELLENT PROOF — Istilah Baru Pengganti "Premium"

Bukan sekadar ganti nama — **konsepnya berbeda**:

| Aspek | Premium (dulu) | Excellent Proof (sekarang) |
|---|---|---|
| **Syarat** | Score ≥ 85 | Score ≥ 85 |
| **Validasi** | ❌ Dilewati | ✅ **PALING DALAM** — 3 paralel checks |
| **Waktu** | 0 detik (skip) | < 2 detik |
| **Keputusan** | Langsung kirim | APPROVE / CAUTION / REJECT |
| **Confidence** | Tidak ada | HIGH / MEDIUM / LOW |
| **R:R** | Standar 1:3 | **Superior** — 1:3 s.d 1:5 sesuai konteks |

> **"Excellent Proof = sinyal dengan skor tinggi + validasi ketat + R:R superior"**

---

## 🧠 Adaptive Risk Engine — Fitur Terbaru

Risk yang **pintar membaca situasi pasar XAUUSD**:

### Market Regime Detection
```
TRENDING   → R:R 1:3 – 1:5 | Risk naik 10% | Max concurrency 4
RANGING    → R:R 1:1.5 – 2.5 | Risk turun 20% | Max concurrency 2
VOLATILE   → R:R 1:2 – 3.5 | Risk turun 30% | SL lebih lebar
NEUTRAL    → R:R 1:2.5 – 3 | Risk normal | Max concurrency 3
```

### Session-Aware
```
London/NY Overlap → Spread terendah, risk naik 20%
Asian Session    → Noise tinggi, risk turun 20%
News <30 menit   → SL dilebarkan otomatis
```

### R:R Superior — Dinamis
```
Kondisi        → Target R:R    → Contoh
Trend kuat     → 1:4.0 – 1:5.0 → Entry 2350, SL 2338, TP 2398 (+248 pips)
Range likuid   → 1:2.0 – 1:2.5 → Entry 2350, SL 2340, TP 2370 (+100 pips)
Volatile+likuid → 1:3.0 – 1:3.5 → Entry 2350, SL 2330, TP 2410 (+180 pips)
```

### Position Sizing Adaptif
```
Base risk: 1.5%
+ Score ≥ 90       → +0.15%
+ R:R ≥ 4.0        → +0.15%
+ Volatilitas ≤ 2  → +0.10%
- Volatilitas ≥ 4  → -0.20%
- Ranging market   → -20%
- Volatile market  → -30%
```

---

## 📋 Cara Pakai

```bash
# Clone
git clone https://github.com/Abdul786-crypto/xauusd-premium-signals.git
cd xauusd-premium-signals
./setup.sh

# Scan sinyal
python src/main.py --once

# Catat hasil exit (TP/SL hit)
python scripts/update_exit.py XAU-20250717-01 2367.80 TP_HIT
python scripts/update_exit.py XAU-20250717-01 2338.20 SL_HIT

# Laporan
python src/main.py --weekly
python src/main.py --monthly
```

---

## 📊 Grade Sinyal

| Grade | Threshold | Validasi | Tindakan |
|---|---|---|---|
| 🔥 **EXCELLENT PROOF** | ≥ 85/100 | **Dalam** (3 paralel checks) | Kirim + label khusus |
| ✅ **STANDARD** | 75-84/100 | Ringan | Kirim |
| ⏳ **HOLD** | 60-74/100 | — | Tunggu konfirmasi |
| ❌ SKIP | < 60/100 | — | Skip |

---

## 📈 Contoh Output Telegram

```
━━━━━━━━━━━━━━━━━━━━━━
🔥 EXCELLENT PROOF
🟢 XAUUSD SIGNAL XAU-20250717-01
━━━━━━━━━━━━━━━━━━━━━━
📊 DIRECTION: BUY LIMIT
💰 ENTRY: 2350.00
🛑 SL: 2338.20 (118 pips | 1.5% Risk)
🎯 TP: 2398.00 (480 pips | R:R 1:4.0)
📈 RISK: 1.5% | Assessment: RENDAH

📊 SCORE: 92/100 | R:R Quality: EXCELLENT
├─ SMC Structure: 92 (H4 BULLISH CHoCH)
├─ Trend Following: 85 (H4>H1>M15 Aligned)
├─ News Momentum: 80 (DXY -0.4%)

📊 REGIME: TRENDING | SESSION: LONDON_NY_OVERLAP
🤖 AI: APPROVE_BUY | ✅ 3/3 checks | 🔥 Excellent Proof

⏳ VALIDITY: 4 Hours
━━━━━━━━━━━━━━━━━━━━━━
#XAUUSD #Gold #ExcellentProof
```

---

## 🔧 Update Tracking

Setelah TP/SL terkena, catat hasilnya:

```bash
# TP Hit
python scripts/update_exit.py XAU-20250717-01 2398.00 TP_HIT
# Output: ✅ XAU-20250717-01 → TP_HIT @ 2398.0 | PnL: +480.0 pips

# SL Hit  
python scripts/update_exit.py XAU-20250717-01 2338.20 SL_HIT
# Output: ✅ XAU-20250717-01 → SL_HIT @ 2338.2 | PnL: -118.0 pips
```

---

**🔥 Excellent Proof — Bukan sekadar skor tinggi, tapi teruji.**
