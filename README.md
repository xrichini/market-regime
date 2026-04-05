# Market Regime (script-first)

Stack minimaliste pour produire un rapport de regime de marche en HTML statique,
sans serveur web et sans scheduler.

## Structure prete a l'emploi

- `SKILL.md`
- `scripts/`
- `assets/`

## Installation

```bash
uv sync --locked
```

## Execution a la demande

```bash
uv run python scripts/generate_market_report.py
```

Sortie par defaut:

- `reports/market_overview_latest.html`

## Variables d'environnement

- `FRED_API_KEY` (optionnelle)
- `ALPHA_VANTAGE_API_KEY` (optionnelle)
- `TRADIER_API_KEY` (optionnelle)
- `USE_YFINANCE` (`1` par defaut)

## Option zero serveur perso: GitHub Actions

Workflow inclus:

- `.github/workflows/market-regime.yml`

Declenchement:

- Manuel (`workflow_dispatch`) depuis l'onglet Actions
- Automatique du lundi au vendredi a 11:30 UTC

Configuration (une seule fois):

1. Ouvrir les settings du repo GitHub.
2. Ajouter les secrets repository:
   - `FRED_API_KEY`
   - `ALPHA_VANTAGE_API_KEY`
   - `TRADIER_API_KEY`
3. Commit/push du projet.

Execution depuis smartphone:

1. Ouvrir GitHub (app mobile ou navigateur).
2. Aller dans `Actions` > `market-regime-report`.
3. Lancer `Run workflow`.

Resultat:

- Le workflow genere `reports/market_overview_latest.html`.
- Le HTML est affiche en fin de workflow (logs + job summary).
- Le fichier est telechargeable dans les artifacts sous le nom `market-regime-report`.
- Le HTML est aussi publie automatiquement sur GitHub Pages.

URL smartphone:

- `https://<owner>.github.io/<repo>/`

Exemple:

- `https://xavier.github.io/market-overview/`

Note:

- Activer GitHub Pages en mode `GitHub Actions` dans les settings du repo
   la premiere fois si necessaire.

## Sources et indicateurs

- VIX (FRED), HY OAS (FRED)
- SPY vs MA20/MA50/MA200, RSI14 (yfinance)
- Structure VIX (`^VIX` vs `^VIX3M`, yfinance)
- TLT daily move (Alpha Vantage ou yfinance)
