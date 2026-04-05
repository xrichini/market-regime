---
name: market-regime
description: Build an on-demand market regime report from FRED, Alpha Vantage, Tradier (optional), and yfinance, then render a static HTML dashboard. Use this skill whenever the user asks for market regime/risk-on-risk-off analysis, indicator-table reports, pre-market market checks, or wants to refresh a browser-viewable report without running a web server.
---

# Market Regime Skill

## Objective
Produce a static HTML market regime report on demand, with no FastAPI runtime and no scheduler requirement.

## Triggering Guidance
Use this skill when prompts mention any of:
- market regime
- risk-on / risk-off
- pre-market snapshot
- indicator table dashboard
- refresh market overview HTML

Use this skill even if the user does not explicitly say "skill".

## Project Layout
- `SKILL.md`
- `scripts/config.py`
- `scripts/collectors.py`
- `scripts/scoring.py`
- `scripts/generate_market_report.py`
- `assets/market_overview_report.html`

## API Keys Setup
API keys are read from environment variables (or a `.env` file). The script
searches for `.env` in this order:
1. Skill root directory (where the skill was extracted / project root)
2. Current working directory
3. `~/.agents/skills/market-regime/.env` ← **recommended for Claude Desktop**
4. `~/.config/market-regime/.env` (fallback)

Create `C:\Users\Xavier\.agents\skills\market-regime\.env` (Windows) with:
```
FRED_API_KEY=your_fred_key
ALPHA_VANTAGE_API_KEY=your_av_key
TRADIER_API_KEY=your_tradier_key   # optional
```

`yfinance` data (SPY, VIX, TLT) requires no API key.

## Runtime Flow
1. `generate_market_report.py` auto-installs missing packages (jinja2, requests, yfinance, python-dotenv).
2. Load API keys from `.env` (searched in multiple locations — see above).
3. Collect market data with `scripts/collectors.py`.
4. Compute statuses and regime with `scripts/scoring.py`.
5. Render HTML using `assets/market_overview_report.html`.

## Command
```bash
python scripts/generate_market_report.py
```

## Expected Output
- `reports/market_overview_latest.html`

## Data Sources
- FRED: `VIXCLS`, `BAMLH0A0HYM2`
- yfinance: SPY, TLT, USO, UUP, `^VIX`, `^VIX3M`
- Alpha Vantage: TLT/USO/UUP fallback
- Tradier: optional quote extension

## Indicator Set
- SPY vs MA20/MA50/MA200
- RSI14
- VIX level
- VIX term structure slope
- HY OAS
- TLT daily move

## Constraints
- No server dependency for core workflow
- No automatic scheduler required
- Graceful handling of missing API keys or source outages
