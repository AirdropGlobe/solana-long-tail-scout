"""CoinGecko client.

Supports three access modes, selected by environment variables:

* ``COINGECKO_PLAN=analyst`` uses the Pro API host with the
  ``x-cg-pro-api-key`` header. This is the plan granted for the
  Superteam hackathon.
* ``COINGECKO_PLAN=demo`` uses the public host with the
  ``x-cg-demo-api-key`` header.
* ``COINGECKO_PLAN=public`` sends no key and is rate limited.

The key itself is read from ``COINGECKO_API_KEY`` and is never logged.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


class CoinGeckoError(RuntimeError):
    pass


class CoinGecko:
    def __init__(self, api_key: str | None = None, plan: str | None = None,
                 timeout: float = 20.0):
        self.api_key = api_key if api_key is not None else os.getenv("COINGECKO_API_KEY", "")
        self.plan = (plan or os.getenv("COINGECKO_PLAN", "")).strip().lower()
        if not self.plan:
            self.plan = "analyst" if self.api_key else "public"
        self.timeout = timeout
        self.calls = 0
        if self.plan == "analyst":
            self.base = "https://pro-api.coingecko.com/api/v3"
        else:
            self.base = "https://api.coingecko.com/api/v3"

    def _headers(self) -> dict:
        headers = {"Accept": "application/json", "User-Agent": "solana-long-tail-scout/1.0"}
        if self.api_key and self.plan == "analyst":
            headers["x-cg-pro-api-key"] = self.api_key
        elif self.api_key and self.plan == "demo":
            headers["x-cg-demo-api-key"] = self.api_key
        return headers

    def get(self, path: str, params: dict | None = None, retries: int = 2):
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            request = urllib.request.Request(url, headers=self._headers())
            try:
                self.calls += 1
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", "replace")[:300]
                last_error = CoinGeckoError(f"CoinGecko HTTP {exc.code} on {path}: {body}")
                if exc.code == 429 and attempt < retries:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise last_error from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_error = CoinGeckoError(f"CoinGecko unreachable on {path}: {exc}")
                if attempt < retries:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                raise last_error from exc
        raise last_error or CoinGeckoError("CoinGecko request failed")

    def ping(self) -> dict:
        return self.get("/ping")

    def solana_markets(self, per_page: int = 250) -> list[dict]:
        """Market rows for the whole Solana ecosystem category."""
        return self.get("/coins/markets", {
            "vs_currency": "usd",
            "category": "solana-ecosystem",
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": 1,
            "sparkline": "false",
            "price_change_percentage": "24h,7d,30d",
        })

    def coin_detail(self, coin_id: str) -> dict:
        """Detail record. The platforms map carries the Solana mint."""
        return self.get(f"/coins/{urllib.parse.quote(coin_id)}", {
            "localization": "false",
            "tickers": "false",
            "market_data": "false",
            "community_data": "false",
            "developer_data": "false",
            "sparkline": "false",
        })

    def trending(self) -> dict:
        return self.get("/search/trending")
