from datetime import datetime, timezone
import sys

import requests

from scripts.config import settings


def _num(value):
    try:
        return float(value)
    except Exception:
        return None


def _close_series(dataframe, symbol: str):
    try:
        columns = dataframe.columns
        if getattr(columns, "nlevels", 1) == 1:
            series = dataframe["Close"]
            return series.dropna()

        key = ("Close", symbol)
        if key in columns:
            return dataframe[key].dropna()

        close_block = dataframe["Close"]
        if hasattr(close_block, "iloc"):
            if getattr(close_block, "ndim", 1) == 1:
                return close_block.dropna()
            return close_block.iloc[:, 0].dropna()
    except Exception:
        return None
    return None


def _safe_get(
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
):
    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
        return response
    except Exception:
        return None


def fred_latest(series_id: str):
    if not settings.fred_api_key:
        return None

    response = _safe_get(
        "https://api.stlouisfed.org/fred/series/observations",
        params={
            "series_id": series_id,
            "api_key": settings.fred_api_key,
            "file_type": "json",
            "sort_order": "asc",
        },
    )
    if not response:
        return None

    observations = [
        row
        for row in response.json().get("observations", [])
        if row.get("value") != "."
    ]
    if not observations:
        return None

    last = observations[-1]
    prev = observations[-2] if len(observations) > 1 else None
    return {
        "value": _num(last["value"]),
        "prev": _num(prev["value"]) if prev else None,
        "date": last["date"],
    }


def yfinance_latest(symbol: str):
    if not settings.use_yfinance:
        return None

    try:
        import yfinance as yf

        data = yf.download(
            symbol,
            period="10d",
            interval="1d",
            progress=False,
            auto_adjust=False,
        )
        if data is None or data.empty:
            return None

        closes = _close_series(data, symbol)
        if closes is None or closes.empty:
            return None

        close = float(closes.iloc[-1])
        prev = float(closes.iloc[-2]) if len(closes) > 1 else None
        pct = ((close - prev) / prev * 100) if close and prev else None
        return {
            "value": close,
            "prev": prev,
            "pct": pct,
            "date": str(data.index[-1].date()),
        }
    except Exception:
        print(
            f"[collector] yfinance_latest failed for {symbol}",
            file=sys.stderr,
        )
        return None


def alpha_daily(symbol: str):
    if not settings.alpha_vantage_api_key:
        return None

    response = _safe_get(
        "https://www.alphavantage.co/query",
        params={
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "apikey": settings.alpha_vantage_api_key,
        },
    )
    if not response:
        return None

    series = response.json().get("Time Series (Daily)", {})
    if not series:
        return None

    dates = sorted(series.keys())
    last = series[dates[-1]]
    prev = series[dates[-2]] if len(dates) > 1 else None
    close = _num(last.get("4. close"))
    prev_close = _num(prev.get("4. close")) if prev else None
    pct = (
        ((close - prev_close) / prev_close * 100)
        if close and prev_close
        else None
    )
    return {
        "value": close,
        "prev": prev_close,
        "pct": pct,
        "date": dates[-1],
    }


def yfinance_technicals(symbol: str = "SPY"):
    if not settings.use_yfinance:
        return None

    try:
        import yfinance as yf

        data = yf.download(
            symbol,
            period="2y",
            interval="1d",
            progress=False,
            auto_adjust=False,
        )
        if data is None or data.empty:
            return None

        closes = _close_series(data, symbol)
        if closes is None or len(closes) < 210:
            return None

        close = float(closes.iloc[-1])
        sma20 = float(closes.rolling(20).mean().iloc[-1])
        sma50 = float(closes.rolling(50).mean().iloc[-1])
        sma200 = float(closes.rolling(200).mean().iloc[-1])

        delta = closes.diff()
        gain = delta.clip(lower=0).rolling(14).mean().iloc[-1]
        loss = (-delta.clip(upper=0)).rolling(14).mean().iloc[-1]
        rsi14 = 100.0 if loss == 0 else 100 - (100 / (1 + (gain / loss)))

        return {
            "symbol": symbol,
            "date": str(closes.index[-1].date()),
            "close": close,
            "sma20": sma20,
            "sma50": sma50,
            "sma200": sma200,
            "pct_vs_sma20": ((close / sma20) - 1) * 100 if sma20 else None,
            "pct_vs_sma50": ((close / sma50) - 1) * 100 if sma50 else None,
            "pct_vs_sma200": ((close / sma200) - 1) * 100 if sma200 else None,
            "rsi14": float(rsi14),
        }
    except Exception:
        print(
            f"[collector] yfinance_technicals failed for {symbol}",
            file=sys.stderr,
        )
        return None


def yfinance_vix_term_structure():
    if not settings.use_yfinance:
        return None

    try:
        spot = yfinance_latest("^VIX")
        three_month = yfinance_latest("^VIX3M")
        if not spot or not three_month:
            return None

        vix_spot = spot.get("value")
        vix_3m = three_month.get("value")
        if not vix_spot or not vix_3m:
            return None

        slope = ((vix_3m / vix_spot) - 1) * 100
        return {
            "vix_spot": vix_spot,
            "vix_3m": vix_3m,
            "slope_pct": slope,
            "date": spot.get("date") or three_month.get("date"),
        }
    except Exception:
        print(
            "[collector] yfinance_vix_term_structure failed",
            file=sys.stderr,
        )
        return None


def tradier_options_summary():
    if not settings.tradier_api_key:
        return None

    response = _safe_get(
        "https://api.tradier.com/v1/markets/quotes",
        headers={
            "Authorization": f"Bearer {settings.tradier_api_key}",
            "Accept": "application/json",
        },
        params={"symbols": "SPY"},
    )
    return response.json() if response else None


def collect_market_data():
    return {
        "vix": fred_latest("VIXCLS"),
        "hy_oas": fred_latest("BAMLH0A0HYM2"),
        "tlt": alpha_daily("TLT") or yfinance_latest("TLT"),
        "oil_proxy": alpha_daily("USO") or yfinance_latest("USO"),
        "usd_proxy": alpha_daily("UUP") or yfinance_latest("UUP"),
        "sp500": yfinance_latest("SPY"),
        "spy_technicals": yfinance_technicals("SPY"),
        "vix_term": yfinance_vix_term_structure(),
        "put_call": None,
        "fed_comments": None,
        "tradier": tradier_options_summary(),
        "collected_at": datetime.now(timezone.utc).isoformat(),
    }
