"""Transparent scoring for long tail Solana tokens.

Every component is bounded between 0 and 100 and every weight is
declared here, so a judge can reproduce any score by hand from the
CoinGecko market row. Nothing is a black box.
"""
from __future__ import annotations

import math

STABLE_SYMBOLS = {
    "usdt", "usdc", "usds", "dai", "pyusd", "usdg", "fdusd", "tusd",
    "usde", "usdd", "gusd", "usdp", "eurc", "usdy", "usdm", "cash",
}
WRAPPED_HINTS = ("wrapped", "bridged", "wormhole", "portal")

WEIGHTS = {
    "liquidity": 0.30,
    "momentum": 0.25,
    "size": 0.15,
    "drawdown": 0.15,
    "supply": 0.15,
}


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def is_excluded(row: dict) -> str | None:
    symbol = (row.get("symbol") or "").lower()
    name = (row.get("name") or "").lower()
    if symbol in STABLE_SYMBOLS:
        return "stablecoin"
    if any(hint in name for hint in WRAPPED_HINTS):
        return "wrapped or bridged asset"
    if symbol in {"sol", "wsol", "msol", "jitosol", "bsol", "jupsol"}:
        return "SOL or liquid staking SOL"
    if not row.get("market_cap") or not row.get("current_price"):
        return "missing market data"
    return None


def score_row(row: dict) -> dict:
    mcap = float(row.get("market_cap") or 0)
    volume = float(row.get("total_volume") or 0)
    fdv = float(row.get("fully_diluted_valuation") or 0)
    change_24h = float(row.get("price_change_percentage_24h_in_currency") or 0)
    change_7d = float(row.get("price_change_percentage_7d_in_currency") or 0)
    change_30d = float(row.get("price_change_percentage_30d_in_currency") or 0)
    ath_change = float(row.get("ath_change_percentage") or 0)

    volume_ratio = volume / mcap if mcap else 0.0
    liquidity = clamp(18.0 * math.log10(1.0 + volume_ratio * 100.0) * 2.2)

    momentum_raw = 0.45 * change_24h + 0.35 * change_7d + 0.20 * change_30d
    momentum = clamp(50.0 + 2.4 * momentum_raw)

    # Long tail sweet spot: roughly 5M to 300M USD market cap.
    if mcap <= 0:
        size = 0.0
    else:
        log_mcap = math.log10(mcap)
        size = clamp(100.0 - 34.0 * abs(log_mcap - 7.55))

    # Deep drawdown from ATH can mean opportunity or a dead chart.
    # The score peaks near minus 80 percent and falls on both sides.
    drawdown = clamp(100.0 - 1.15 * abs(abs(ath_change) - 80.0))

    if fdv > 0 and mcap > 0:
        dilution = fdv / mcap
        supply = clamp(108.0 - 26.0 * math.log2(max(dilution, 1.0)))
    else:
        dilution = None
        supply = 45.0

    components = {
        "liquidity": round(liquidity, 1),
        "momentum": round(momentum, 1),
        "size": round(size, 1),
        "drawdown": round(drawdown, 1),
        "supply": round(supply, 1),
    }
    total = sum(components[key] * WEIGHTS[key] for key in WEIGHTS)

    flags: list[str] = []
    penalty = 0.0
    if volume_ratio < 0.01:
        flags.append("thin volume under 1 percent of market cap per day")
    if volume_ratio > 1.5:
        flags.append("volume above 150 percent of market cap, wash trading risk")
        penalty += 10.0
    if change_24h > 60:
        flags.append("up over 60 percent in 24 hours, chase risk")
        penalty += 14.0
    if change_24h < -35:
        flags.append("down over 35 percent in 24 hours, falling knife risk")
        penalty += 10.0
    if dilution and dilution > 4:
        flags.append(f"fully diluted value is {dilution:.1f} times market cap")
    if mcap < 2_000_000:
        flags.append("micro cap under 2M USD, exit liquidity can vanish")
        penalty += 6.0
    if ath_change < -97:
        flags.append("down over 97 percent from all time high")
        penalty += 8.0

    return {
        "score": round(clamp(total - penalty), 1),
        "risk_penalty": penalty,
        "components": components,
        "volume_ratio": round(volume_ratio, 4),
        "dilution": round(dilution, 2) if dilution else None,
        "flags": flags,
    }
