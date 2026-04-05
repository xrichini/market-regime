from datetime import datetime, timezone

THRESHOLDS = {
    "vix_risk_off": 25,
    "vix_pref_low": 10,
    "vix_pref_high": 18,
    "hy_oas": 450,
    "tlt_move": 2,
    "vix_contango_min": 1.5,
}


def _status_and_comment_spy_vs_ma(value_pct: float | None, ma_label: str):
    if value_pct is None:
        return "NEUTRAL", f"Insufficient data for {ma_label} relation."
    if value_pct > 0 and value_pct < 8:
        return "RISK_ON", f"Price above {ma_label} without overextension."
    if value_pct <= 0:
        return "DEFENSIVE", f"Price below {ma_label}, trend weakening."
    return "NEUTRAL", f"Price above {ma_label} but extended."


def _status_and_comment_rsi(rsi14: float | None):
    if rsi14 is None:
        return "NEUTRAL", "RSI unavailable."
    if 55 <= rsi14 <= 80:
        return "RISK_ON", "Momentum constructive without excess."
    if rsi14 < 45:
        return "DEFENSIVE", "Weak momentum profile."
    return "NEUTRAL", "Momentum mixed or overbought."


def _status_and_comment_vix(vix: float | None):
    if vix is None:
        return "NEUTRAL", "VIX unavailable."
    if vix > THRESHOLDS["vix_risk_off"]:
        return "DEFENSIVE", "Volatility stress is elevated."
    if THRESHOLDS["vix_pref_low"] <= vix <= THRESHOLDS["vix_pref_high"]:
        return "RISK_ON", "Volatility is in preferred range."
    return "NEUTRAL", "Volatility is outside preferred range."


def _status_and_comment_vix_term(slope_pct: float | None):
    if slope_pct is None:
        return "NEUTRAL", "VIX term structure unavailable."
    if slope_pct > THRESHOLDS["vix_contango_min"]:
        return "RISK_ON", "Positive contango supports risk taking."
    if slope_pct < 0:
        return "DEFENSIVE", "Backwardation is a stress signal."
    return "NEUTRAL", "Term structure is flat/mixed."


def _status_and_comment_hy_oas(hy_oas: float | None):
    if hy_oas is None:
        return "NEUTRAL", "HY OAS unavailable."
    if hy_oas > THRESHOLDS["hy_oas"]:
        return "DEFENSIVE", "Credit spreads indicate stress."
    return "RISK_ON", "Credit spreads remain orderly."


def _status_and_comment_tlt_move(tlt_pct: float | None):
    if tlt_pct is None:
        return "NEUTRAL", "TLT move unavailable."
    if tlt_pct > THRESHOLDS["tlt_move"]:
        return "DEFENSIVE", "Strong bond bid suggests risk-off behavior."
    if tlt_pct > 1:
        return "NEUTRAL", "Moderate bond bid, monitor risk appetite."
    return "RISK_ON", "No abnormal flight-to-safety signal."


def _score_for_status(status: str, weight: float):
    if status == "DEFENSIVE":
        return weight
    if status == "NEUTRAL":
        return weight * 0.5
    return 0.0


def _fmt(value: float | None):
    if value is None:
        return None
    return round(value, 2)


def _hy_to_bps(hy_raw: float | None):
    if hy_raw is None:
        return None
    # FRED BAMLH0A0HYM2 is generally in percent terms (e.g. 3.17).
    # Normalize to bps so threshold 450 is meaningful.
    if hy_raw < 50:
        return hy_raw * 100
    return hy_raw


def build_snapshot(data: dict):
    rows = []

    def add(indicator, value, target, signal_status, weight, comment, source):
        score = _score_for_status(signal_status, weight)
        rows.append(
            {
                "indicator": indicator,
                "value": value,
                "target": target,
                "signal_status": signal_status,
                "weight": weight,
                "score": score,
                "comment": comment,
                "source": source,
            }
        )

    tech = data.get("spy_technicals") or {}
    pct20 = tech.get("pct_vs_sma20")
    pct50 = tech.get("pct_vs_sma50")
    pct200 = tech.get("pct_vs_sma200")
    rsi14 = tech.get("rsi14")

    status, comment = _status_and_comment_spy_vs_ma(pct20, "20-Day MA")
    add(
        "SPY Price vs 20-Day MA",
        f"{_fmt(pct20)}%" if pct20 is not None else None,
        "Above 20-Day MA, not too extended",
        status,
        1,
        comment,
        "yfinance SPY",
    )

    status, comment = _status_and_comment_spy_vs_ma(pct50, "50-Day MA")
    add(
        "SPY Price vs 50-Day MA",
        f"{_fmt(pct50)}%" if pct50 is not None else None,
        "Above 50-Day MA, not too extended",
        status,
        1,
        comment,
        "yfinance SPY",
    )

    status, comment = _status_and_comment_spy_vs_ma(pct200, "200-Day MA")
    add(
        "SPY Price vs 200-Day MA",
        f"{_fmt(pct200)}%" if pct200 is not None else None,
        "Above 200-Day MA, not too extended",
        status,
        1,
        comment,
        "yfinance SPY",
    )

    status, comment = _status_and_comment_rsi(rsi14)
    add(
        "14-Day RSI",
        _fmt(rsi14),
        "Preferred range: 55-80",
        status,
        1,
        comment,
        "yfinance SPY",
    )

    vix = (data.get("vix") or {}).get("value")
    status, comment = _status_and_comment_vix(vix)
    add(
        "VIX",
        _fmt(vix),
        "Preferred range: 10-18",
        status,
        2,
        comment,
        "FRED VIXCLS",
    )

    slope_pct = (data.get("vix_term") or {}).get("slope_pct")
    status, comment = _status_and_comment_vix_term(slope_pct)
    add(
        "VIX Term Structure",
        f"{_fmt(slope_pct)}%" if slope_pct is not None else None,
        "> +1.5% slope (contango)",
        status,
        1,
        comment,
        "yfinance ^VIX / ^VIX3M",
    )

    hy_raw = (data.get("hy_oas") or {}).get("value")
    hy_oas = _hy_to_bps(hy_raw)
    status, comment = _status_and_comment_hy_oas(hy_oas)
    add(
        "HY OAS",
        _fmt(hy_oas),
        "<= 450 bps",
        status,
        2,
        comment,
        "FRED BAMLH0A0HYM2",
    )

    tlt_pct = (data.get("tlt") or {}).get("pct")
    status, comment = _status_and_comment_tlt_move(tlt_pct)
    add(
        "TLT Daily Move",
        f"{_fmt(tlt_pct)}%" if tlt_pct is not None else None,
        "< 2% up-move",
        status,
        1,
        comment,
        "Alpha Vantage / yfinance TLT",
    )

    total_score = sum(row["score"] for row in rows)
    defensive_count = sum(
        1 for row in rows if row["signal_status"] == "DEFENSIVE"
    )
    neutral_count = sum(1 for row in rows if row["signal_status"] == "NEUTRAL")
    risk_on_count = sum(1 for row in rows if row["signal_status"] == "RISK_ON")

    if defensive_count >= 3 or total_score >= 4:
        regime = "DEFENSIVE"
    elif defensive_count >= 1 or neutral_count >= 3 or total_score >= 2:
        regime = "CAUTION"
    else:
        regime = "RISK ON"

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "regime": regime,
        "total_score": round(total_score, 2),
        "risk_on_count": risk_on_count,
        "yellow_count": neutral_count,
        "red_count": defensive_count,
        "rows": rows,
    }
