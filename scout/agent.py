"""The agent loop: plan, fetch, score, verify on Solana, explain.

The deterministic analyst below is the default brain. It needs no
paid model, so the demo is free and reproducible. An optional
OpenAI compatible model can rewrite the final brief when the
``LLM_API_KEY`` environment variable is present.
"""
from __future__ import annotations

import json
import os
import urllib.request

from .coingecko import CoinGecko, CoinGeckoError
from .fixtures import SAMPLE_ROWS
from .scoring import is_excluded, score_row
from .solana import Solana

THEMES = {
    "defi": ("dex", "swap", "lend", "yield", "perp", "finance", "protocol"),
    "meme": ("meme", "dog", "cat", "pepe", "frog", "inu"),
    "ai": ("ai", "agent", "neural", "compute", "data"),
    "gaming": ("game", "gaming", "play", "quest", "metaverse"),
    "depin": ("depin", "wireless", "sensor", "network", "mapping", "storage"),
    "rwa": ("rwa", "real world", "treasury", "stock", "gold", "estate"),
    "infra": ("oracle", "bridge", "rpc", "index", "wallet", "infra"),
}


def parse_intent(query: str) -> dict:
    text = (query or "").lower()
    theme = None
    for name, hints in THEMES.items():
        if name in text or any(hint in text for hint in hints):
            theme = name
            break
    max_mcap = 500_000_000
    if "micro" in text:
        max_mcap = 50_000_000
    elif "small" in text or "long tail" in text or "undervalued" in text:
        max_mcap = 300_000_000
    elif "large" in text or "blue chip" in text:
        max_mcap = 5_000_000_000
    count = 5
    for word in text.split():
        if word.isdigit() and 1 <= int(word) <= 10:
            count = int(word)
    return {"theme": theme, "max_mcap": max_mcap, "count": count,
            "risk": "aggressive" if "aggressive" in text or "degen" in text else "balanced"}


def _theme_match(row: dict, theme: str | None) -> bool:
    if not theme:
        return True
    haystack = f"{row.get('id','')} {row.get('name','')} {row.get('symbol','')}".lower()
    return theme in haystack or any(hint in haystack for hint in THEMES[theme])


def _explain(row: dict, scored: dict) -> str:
    parts = []
    ratio = scored["volume_ratio"]
    parts.append(
        f"daily volume is {ratio * 100:.1f} percent of market cap")
    change_7d = row.get("price_change_percentage_7d_in_currency") or 0
    parts.append(f"7 day momentum is {change_7d:+.1f} percent")
    ath = row.get("ath_change_percentage") or 0
    parts.append(f"price sits {abs(ath):.0f} percent below the all time high")
    if scored["dilution"]:
        parts.append(
            f"fully diluted value is {scored['dilution']:.1f} times market cap")
    return "; ".join(parts) + "."


class ScoutAgent:
    def __init__(self, coingecko: CoinGecko | None = None,
                 solana: Solana | None = None):
        self.coingecko = coingecko or CoinGecko()
        self.solana = solana or Solana()

    def run(self, query: str, mode: str = "live") -> dict:
        intent = parse_intent(query)
        steps: list[str] = []
        steps.append(
            f"Plan: scan the Solana ecosystem on CoinGecko, keep market cap "
            f"under {intent['max_mcap'] / 1e6:.0f}M USD"
            + (f", theme {intent['theme']}" if intent["theme"] else "")
            + f", return {intent['count']} candidates.")

        if mode == "demo":
            rows = [dict(row) for row in SAMPLE_ROWS]
            steps.append("Fetch: offline demo mode, sample rows in CoinGecko shape.")
            source = "sample data, offline demo"
        else:
            rows = self.coingecko.solana_markets()
            steps.append(
                f"Fetch: CoinGecko /coins/markets category solana-ecosystem "
                f"returned {len(rows)} rows, plan {self.coingecko.plan}.")
            source = "CoinGecko live API"

        kept, excluded = [], 0
        for row in rows:
            reason = is_excluded(row)
            if reason or float(row.get("market_cap") or 0) > intent["max_mcap"]:
                excluded += 1
                continue
            if intent["theme"] and not _theme_match(row, intent["theme"]):
                excluded += 1
                continue
            scored = score_row(row)
            kept.append((scored["score"], row, scored))
        kept.sort(key=lambda item: item[0], reverse=True)
        steps.append(
            f"Score: {len(kept)} tokens scored on liquidity, momentum, size, "
            f"drawdown and supply. {excluded} rows excluded as stablecoins, "
            f"wrapped assets, oversized or off theme.")

        # A theme filter can empty the list on live data because names
        # rarely carry the theme word. Fall back to the full ranking
        # and say so, instead of returning nothing.
        if not kept and intent["theme"] and mode != "demo":
            steps.append("Theme filter matched nothing by name, so the full "
                         "Solana ranking is used and labelled as such.")
            return self._run_unthemed(query, intent, rows, steps, source)

        picks = []
        for _, row, scored in kept[: intent["count"]]:
            pick = {
                "id": row.get("id"), "symbol": (row.get("symbol") or "").upper(),
                "name": row.get("name"), "price_usd": row.get("current_price"),
                "market_cap_usd": row.get("market_cap"),
                "volume_24h_usd": row.get("total_volume"),
                "rank": row.get("market_cap_rank"),
                "score": scored["score"], "components": scored["components"],
                "flags": scored["flags"], "why": _explain(row, scored),
                "solana": None, "jupiter": None,
            }
            if mode != "demo":
                pick.update(self._verify_on_solana(row))
            picks.append(pick)
        if mode != "demo":
            steps.append(
                "Verify: each shortlisted mint was read from Solana RPC and "
                "quoted through Jupiter for 0.1 SOL. Read only, nothing signed.")
        else:
            steps.append("Verify: skipped in offline demo mode.")

        report = {
            "query": query, "mode": mode, "source": source,
            "intent": intent, "steps": steps, "picks": picks,
            "attribution": "Market data by CoinGecko. On chain checks via Solana RPC and Jupiter.",
            "disclaimer": "Research tool only. This is not financial advice.",
        }
        report["brief"] = self._brief(report)
        return report

    def _run_unthemed(self, query, intent, rows, steps, source):
        intent = dict(intent, theme=None)
        kept = []
        for row in rows:
            if is_excluded(row):
                continue
            if float(row.get("market_cap") or 0) > intent["max_mcap"]:
                continue
            scored = score_row(row)
            kept.append((scored["score"], row, scored))
        kept.sort(key=lambda item: item[0], reverse=True)
        picks = []
        for _, row, scored in kept[: intent["count"]]:
            pick = {
                "id": row.get("id"), "symbol": (row.get("symbol") or "").upper(),
                "name": row.get("name"), "price_usd": row.get("current_price"),
                "market_cap_usd": row.get("market_cap"),
                "volume_24h_usd": row.get("total_volume"),
                "rank": row.get("market_cap_rank"),
                "score": scored["score"], "components": scored["components"],
                "flags": scored["flags"], "why": _explain(row, scored),
                "solana": None, "jupiter": None,
            }
            pick.update(self._verify_on_solana(row))
            picks.append(pick)
        report = {
            "query": query, "mode": "live", "source": source,
            "intent": intent, "steps": steps, "picks": picks,
            "attribution": "Market data by CoinGecko. On chain checks via Solana RPC and Jupiter.",
            "disclaimer": "Research tool only. This is not financial advice.",
        }
        report["brief"] = self._brief(report)
        return report

    def _verify_on_solana(self, row: dict) -> dict:
        try:
            detail = self.coingecko.coin_detail(row["id"])
        except (CoinGeckoError, KeyError) as exc:
            return {"solana": {"exists": None, "error": str(exc)}, "jupiter": None}
        mint = (detail.get("platforms") or {}).get("solana")
        if not mint:
            return {"solana": {"exists": False,
                               "error": "CoinGecko lists no Solana mint for this coin"},
                    "jupiter": None}
        solana = self.solana.verify_mint(mint)
        jupiter = self.solana.jupiter_quote(mint) if solana.get("exists") else None
        return {"solana": solana, "jupiter": jupiter}

    def _brief(self, report: dict) -> str:
        picks = report["picks"]
        if not picks:
            return "No candidate passed the filters. Widen the market cap ceiling."
        top = picks[0]
        lines = [
            f"Top candidate {top['name']} ({top['symbol']}) scores "
            f"{top['score']:.1f} out of 100. {top['why']}"
        ]
        verified = [p for p in picks if (p.get("solana") or {}).get("exists")]
        tradable = [p for p in picks if (p.get("jupiter") or {}).get("tradable")]
        if report["mode"] != "demo":
            lines.append(
                f"{len(verified)} of {len(picks)} mints verified on Solana "
                f"mainnet and {len(tradable)} of {len(picks)} quoted tradable "
                f"through Jupiter.")
        flagged = [p for p in picks if p["flags"]]
        if flagged:
            lines.append(
                f"{len(flagged)} candidates carry risk flags. Read the flags "
                f"before acting on any score.")
        text = " ".join(lines)
        return self._llm_rewrite(text, report) or text

    def _llm_rewrite(self, text: str, report: dict) -> str | None:
        api_key = os.getenv("LLM_API_KEY", "")
        if not api_key:
            return None
        base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        payload = json.dumps({
            "model": model,
            "messages": [
                {"role": "system", "content":
                 "Rewrite the analyst brief in plain English. Keep every "
                 "number exact. Add no new claim. Two short paragraphs max."},
                {"role": "user", "content": text},
            ],
            "temperature": 0.2,
        }).encode("utf-8")
        request = urllib.request.Request(
            base + "/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {api_key}"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip()
        except Exception:
            return None
