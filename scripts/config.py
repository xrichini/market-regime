import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

# Search for .env in multiple locations so the skill works both locally and
# when extracted to a temp directory by Claude Desktop.
_env_candidates = [
    ROOT / ".env",                                                      # project root (local dev)
    Path.cwd() / ".env",                                               # wherever the script is run from
    Path.home() / ".agents" / "skills" / "market-regime" / ".env",    # Claude Desktop skill folder
    Path.home() / ".config" / "market-regime" / ".env",               # fallback user-level config
]
for _candidate in _env_candidates:
    if _candidate.exists():
        load_dotenv(_candidate)
        break


class Settings:
    def __init__(self) -> None:
        self.fred_api_key = os.getenv("FRED_API_KEY", "")
        self.alpha_vantage_api_key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
        self.tradier_api_key = os.getenv("TRADIER_API_KEY", "")
        self.use_yfinance = os.getenv("USE_YFINANCE", "1") == "1"


settings = Settings()
