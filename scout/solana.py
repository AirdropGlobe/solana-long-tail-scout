"""Read only Solana verification.

Two independent checks run for every shortlisted token:

1. The mint account is read from a Solana RPC node with
   ``getAccountInfo`` and ``getTokenSupply``. This proves the mint
   CoinGecko lists really exists on Solana mainnet and shows which
   token program owns it, SPL Token or Token 2022.
2. A Jupiter quote for 0.1 SOL into the token proves the token is
   actually tradable on Solana DEX liquidity right now and measures
   price impact. No transaction is built or signed.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

WSOL_MINT = "So11111111111111111111111111111111111111112"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"


class Solana:
    def __init__(self, rpc_url: str | None = None, timeout: float = 15.0):
        self.rpc_url = rpc_url or os.getenv(
            "SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
        self.timeout = timeout
        self.calls = 0

    def _rpc(self, method: str, params: list):
        payload = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode("utf-8")
        request = urllib.request.Request(
            self.rpc_url, data=payload,
            headers={"Content-Type": "application/json"})
        self.calls += 1
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
        if "error" in body:
            raise RuntimeError(f"Solana RPC {method} error: {body['error']}")
        return body.get("result")

    def verify_mint(self, mint: str) -> dict:
        """Return on chain facts about a mint, or an error field."""
        try:
            info = self._rpc("getAccountInfo", [mint, {"encoding": "base64"}])
            value = (info or {}).get("value")
            if not value:
                return {"mint": mint, "exists": False}
            supply = self._rpc("getTokenSupply", [mint])
            supply_value = (supply or {}).get("value") or {}
            owner = value.get("owner", "")
            program = ("Token 2022" if owner == TOKEN_2022_PROGRAM
                       else "SPL Token" if owner == TOKEN_PROGRAM else owner)
            return {
                "mint": mint,
                "exists": True,
                "program": program,
                "decimals": supply_value.get("decimals"),
                "supply_ui": supply_value.get("uiAmount"),
                "slot": (info or {}).get("context", {}).get("slot"),
            }
        except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            return {"mint": mint, "exists": None, "error": str(exc)}

    def jupiter_quote(self, output_mint: str, lamports: int = 100_000_000) -> dict:
        """Quote 0.1 SOL into the token through Jupiter. Read only."""
        params = urllib.parse.urlencode({
            "inputMint": WSOL_MINT,
            "outputMint": output_mint,
            "amount": lamports,
            "slippageBps": 100,
        })
        url = "https://lite-api.jup.ag/swap/v1/quote?" + params
        try:
            self.calls += 1
            with urllib.request.urlopen(url, timeout=self.timeout) as response:
                quote = json.loads(response.read().decode("utf-8"))
            route = quote.get("routePlan") or []
            labels = [step.get("swapInfo", {}).get("label", "?") for step in route]
            return {
                "tradable": True,
                "out_amount_raw": quote.get("outAmount"),
                "price_impact_pct": float(quote.get("priceImpactPct") or 0),
                "route": labels,
            }
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            return {"tradable": False, "error": str(exc)}
