# SCICC Live Crypto Screener

FastAPI dashboard and API baseline for research-only cryptocurrency market monitoring.

## Included
- CoinGecko market polling for a configurable starter registry.
- USD pricing and USD/INR-derived INR estimates.
- Market cap, FDV, volume, supply, ATH, 24h and 7d change fields when supplied.
- Dashboard search, sector filtering, sorting and per-coin detail panel.
- CoinGecko asset discovery: `GET /api/search?q=bitcoin`.
- Detailed asset metadata: `GET /api/coin/{coingecko_id}`.
- SQLite price snapshots and history.
- Health and manual refresh endpoints.

## Run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r scicc/requirements.txt
uvicorn scicc.app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000.

## Environment
- `COINGECKO_API_KEY`: optional CoinGecko Demo key.
- `POLL_INTERVAL_SECONDS`: polling interval (minimum 30 seconds).
- `SCICC_DB_PATH`: SQLite path.
- `SCICC_HOST`, `SCICC_PORT`: server bind settings.
- `SCICC_CORS_ORIGINS`: comma-separated allowed origins.
- `FX_API_URL`: USD/INR conversion source.

Never commit API keys. Do not expose this server publicly without authentication, rate limiting, HTTPS and production deployment controls.

## Endpoints
- `GET /api/health`
- `GET /api/screener?q=btc&sector=L1&sort=market_cap_usd`
- `POST /api/screener/refresh`
- `GET /api/search?q=bitcoin`
- `GET /api/coin/bitcoin`
- `GET /api/screener/bitcoin/history?limit=100`

## Important limitations
Third-party feeds can be delayed, rate-limited or incomplete. INR values are converted estimates, not executable exchange quotes. Stored history begins when this service first runs; it is not a substitute for exchange OHLCV candles.

This version does not claim to detect rug pulls or certify token safety. It does not independently verify contract ownership privileges, proxy upgrades, liquidity locks, holder concentration, insider wallets, audit scope, vesting/unlocks, bridges, order-book depth or wash trading. These require chain- and venue-specific sources and explicit evidence checks. No trades are executed; this is research software, not financial advice.
