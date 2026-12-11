#!/usr/bin/env python3
"""Command line entry point.

Examples:
    python3 main.py "find 5 undervalued solana tokens"
    python3 main.py "micro cap defi on solana" --demo
    python3 main.py "top solana picks" --json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scout.agent import ScoutAgent  # noqa: E402
from scout.coingecko import CoinGeckoError  # noqa: E402


def load_dotenv() -> None:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def money(value) -> str:
    if value is None:
        return "n/a"
    value = float(value)
    if value >= 1e9:
        return f"${value / 1e9:.2f}B"
    if value >= 1e6:
        return f"${value / 1e6:.1f}M"
    if value >= 1e3:
        return f"${value / 1e3:.1f}K"
    return f"${value:.4f}"


def render(report: dict) -> str:
    lines = []
    lines.append("Solana Long Tail Scout")
    lines.append(f"Query: {report['query']}")
    lines.append(f"Source: {report['source']}")
    lines.append("")
    lines.append("Agent steps")
    for step in report["steps"]:
        lines.append(f"  {step}")
    lines.append("")
    lines.append("Candidates")
    for index, pick in enumerate(report["picks"], 1):
        lines.append(
            f"{index}. {pick['name']} ({pick['symbol']})  score {pick['score']:.1f}/100")
        lines.append(
            f"   price {money(pick['price_usd'])}  market cap "
            f"{money(pick['market_cap_usd'])}  volume 24h "
            f"{money(pick['volume_24h_usd'])}  rank {pick['rank']}")
        comp = pick["components"]
        lines.append(
            "   liquidity {liquidity:.0f}  momentum {momentum:.0f}  "
            "size {size:.0f}  drawdown {drawdown:.0f}  supply {supply:.0f}"
            .format(**comp))
        lines.append(f"   Why: {pick['why']}")
        solana = pick.get("solana") or {}
        if solana.get("exists"):
            lines.append(
                f"   Solana: mint {solana['mint']}  {solana.get('program')}  "
                f"decimals {solana.get('decimals')}")
        elif solana:
            lines.append(f"   Solana: not verified. {solana.get('error', '')}")
        jupiter = pick.get("jupiter") or {}
        if jupiter.get("tradable"):
            route = " to ".join(jupiter.get("route") or ["direct"])
            lines.append(
                f"   Jupiter: 0.1 SOL quote ok, price impact "
                f"{jupiter['price_impact_pct']:.3f} percent, route {route}")
        for flag in pick["flags"]:
            lines.append(f"   Risk flag: {flag}")
    lines.append("")
    lines.append("Brief")
    lines.append(report["brief"])
    lines.append("")
    lines.append(report["attribution"])
    lines.append(report["disclaimer"])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Solana Long Tail Scout")
    parser.add_argument("query", nargs="*",
                        default=["find", "5", "undervalued", "solana", "tokens"])
    parser.add_argument("--demo", action="store_true",
                        help="offline sample data, no key and no network")
    parser.add_argument("--json", action="store_true", help="print raw JSON")
    args = parser.parse_args()
    load_dotenv()
    query = " ".join(args.query)
    agent = ScoutAgent()
    try:
        report = agent.run(query, mode="demo" if args.demo else "live")
    except CoinGeckoError as exc:
        print(f"CoinGecko error: {exc}", file=sys.stderr)
        print("Tip: set COINGECKO_API_KEY in .env, or run with --demo.",
              file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
