#!/bin/bash
# ═══════════════════════════════════════════════
# XAUUSD Premium Signal System — Setup Script
# ═══════════════════════════════════════════════
# Run: chmod +x setup.sh && ./setup.sh

set -e

echo "╔════════════════════════════════════════╗"
echo "║  XAUUSD Premium Signal System Setup   ║"
echo "╚════════════════════════════════════════╝"
echo ""

# ── Check Python ─────────────────────────────
echo "🔍 Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    echo "❌ Python not found. Install Python 3.10+ first."
    exit 1
fi
echo "   Found: $($PYTHON --version)"

# ── Create Virtual Environment ───────────────
echo "🔧 Creating virtual environment..."
$PYTHON -m venv venv
source venv/bin/activate
echo "   ✅ Virtual env created"

# ── Install Dependencies ─────────────────────
echo "📦 Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "   ✅ Dependencies installed"

# ── Setup Environment ────────────────────────
if [ ! -f .env ]; then
    cp .env.example .env
    echo "⚠️  .env file created from template"
    echo "   Edit .env and add your API keys!"
else
    echo "   ✅ .env already exists"
fi

# ── Create Data Directory ────────────────────
mkdir -p data
echo "   ✅ Data directory ready"

# ── Make Scripts Executable ──────────────────
chmod +x scripts/*.py 2>/dev/null || true

echo ""
echo "╔════════════════════════════════════════╗"
echo "║  ✅ Setup Complete!                   ║"
echo "║                                       ║"
echo "║  Next steps:                          ║"
echo "║  1. Edit .env with your API keys      ║"
echo "║  2. source venv/bin/activate          ║"
echo "║  3. python src/main.py                ║"
echo "╚════════════════════════════════════════╝"
