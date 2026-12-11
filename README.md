# Solana Long Tail Scout

An AI research agent for the long tail of Solana. It scans the Solana
ecosystem on CoinGecko, scores every token on liquidity, momentum,
size, drawdown and supply, then verifies each shortlisted mint on
Solana mainnet and quotes it through Jupiter before it writes a brief.

Built for the Superteam Earn bounty "Long Tail AI Agents with
CoinGecko Data". Market data by CoinGecko.

![Dashboard preview](assets/dashboard.png)

## Why this exists

Long tail Solana tokens are where the upside and the traps both live.
A screener alone cannot tell you whether the mint CoinGecko lists
really exists on Solana, whether any DEX liquidity will actually fill
an order, or whether the fully diluted value is five times the market
cap. This agent checks all three before it recommends a closer look.

## How CoinGecko API is used

CoinGecko is the core data source, not a price widget on the side.

* `GET /coins/markets` with `category=solana-ecosystem` returns up to
  250 market rows in one call. Price, market cap, 24 hour volume,
  fully diluted valuation, all time high drawdown and 24 hour, 7 day
  and 30 day price change all come from this response.
* `GET /coins/{id}` is called for every shortlisted token. The
  `platforms.solana` field gives the canonical Solana mint address,
  which is the bridge from market data to on chain verification.
* `GET /search/trending` is wired in the client for trend context.
* `GET /ping` is the health check.

Access modes are selected by environment variables. The hackathon
Analyst plan uses `https://pro-api.coingecko.com/api/v3` with the
`x-cg-pro-api-key` header. A demo key uses the public host with the
`x-cg-demo-api-key` header. With no key the public host still answers
at a lower rate limit, which is how the live proof run in
`docs/live-run.txt` was produced. The key is read from the environment
and is never logged or committed.

Every screen and report carries the attribution line "Market data by
CoinGecko".

## How Solana is used

Solana integration is verification, and it is read only.

1. The mint from CoinGecko is read from a Solana mainnet RPC node
   with `getAccountInfo`. The owner program tells us whether the mint
   is SPL Token or Token 2022.
2. `getTokenSupply` returns decimals and total supply, which can be
   compared against the circulating supply CoinGecko reports.
3. A Jupiter quote for 0.1 SOL into the token proves real DEX
   liquidity exists right now and measures price impact and route.
   No transaction is built, signed or sent. The agent never touches a
   wallet.

A token that CoinGecko lists but Solana cannot verify is labelled
"not verified" in the output instead of being silently trusted.

## The agent

The agent runs a fixed loop and prints every step, so its reasoning
is auditable.

1. Plan. The natural language query is parsed into a theme, a market
   cap ceiling and a candidate count. "Micro cap" means under 50M
   USD, "undervalued" and "long tail" mean under 300M USD.
2. Fetch. One CoinGecko call pulls the Solana ecosystem.
3. Score. Stablecoins, wrapped assets, SOL itself and liquid staking
   SOL are excluded. The rest are scored from 0 to 100 with declared
   weights: liquidity 30 percent, momentum 25 percent, size 15
   percent, drawdown 15 percent, supply 15 percent. Risk flags such
   as chase risk, wash trading volume and heavy dilution subtract
   penalty points.
4. Verify. Shortlisted mints are checked on Solana RPC and quoted
   through Jupiter.
5. Explain. Each pick gets a plain English "why" built from the exact
   numbers, plus every risk flag. The brief counts verified mints and
   tradable quotes.

The default analyst is deterministic and needs no paid model, so the
demo is free and reproducible. Setting `LLM_API_KEY` enables an
optional OpenAI compatible model that rewrites the brief while
keeping every number exact.

## Setup

Requirements: Python 3.10 or newer. There are no third party
dependencies.

```bash
git clone <this repo>
cd coingecko-agent
cp .env.example .env
```

Edit `.env` and set `COINGECKO_API_KEY` to your own key. Keep
`COINGECKO_PLAN=analyst` for the hackathon Analyst access, or set it
to `demo` for a demo key, or `public` for no key. Never commit `.env`.

## Run

Offline demo with sample data in CoinGecko shape. No key and no
network needed.

```bash
python3 main.py "find 3 undervalued solana tokens" --demo
```

Live run against CoinGecko, Solana RPC and Jupiter.

```bash
python3 main.py "find 5 undervalued solana tokens"
python3 main.py "micro cap defi on solana"
python3 main.py "top solana picks" --json
```

Web dashboard.

```bash
python3 server.py
```

Then open http://localhost:8765. The dashboard auto runs the offline
demo and offers a live scout button. The JSON API is
`GET /api/scout?q=find+5+solana+tokens&mode=live`.

Tests.

```bash
python3 -m unittest discover -s tests -v
```

## Example live output

A real live run on 11 December 2026 scanned 250 CoinGecko rows,
scored 189 tokens, and returned 5 candidates whose mints all verified
on Solana mainnet and all quoted tradable through Jupiter. The full
transcript is in `docs/live-run.txt`. Scores move with the market, so
your run will differ.

## Project layout

* `main.py` is the command line entry point.
* `server.py` is the zero dependency web dashboard and JSON API.
* `scout/coingecko.py` is the CoinGecko client with plan handling.
* `scout/solana.py` holds Solana RPC verification and Jupiter quotes.
* `scout/scoring.py` holds the transparent scoring model.
* `scout/agent.py` holds intent parsing and the agent loop.
* `scout/fixtures.py` holds labelled sample data for the offline demo.
* `tests/test_scout.py` covers scoring, intent parsing and demo runs.
* `docs/live-run.txt` is a captured live transcript.
* `docs/SUBMISSION.md` is the Superteam submission checklist.

## Safety and honesty

* Read only. No wallet, no signing, no transaction is ever sent.
* The API key lives only in `.env`, which is gitignored.
  `.env.example` ships with empty values.
* Sample data is labelled sample data everywhere it appears.
* Risk flags are printed next to every score. A high score with a
  chase flag is a warning, not a buy signal.
* This is a research tool. It is not financial advice.

## License

MIT. See `LICENSE`.

## Credits

Dirga Busri, Airdrop Global, Indonesia. Market data by CoinGecko.
On chain checks via Solana RPC and Jupiter.
