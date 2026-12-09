# Exit Radar

One live CoinMarketCap call, read against history: for each of the top 1,000 coins, Exit Radar shows how often coins at the
same rank band and ranking age left the ranking within the next 12 months, and how many ranks a coin is from a band with a
different rate. Base rates, not forecasts or advice.

Status: work in progress (CSV report done; HTML report, watchlist alerts and full documentation next).

## Run it

```bash
# no key needed: replay a recorded run
python3 -m exit_radar --offline tests/fixtures/run --out out/demo

# live: one GET /v1/cryptocurrency/listings/latest call (limit 1000) with your own key
export CMC_API_KEY=...        # your key; it is sent only as the X-CMC_PRO_API_KEY header
python3 -m exit_radar --watch BTC,ETH --out out/live
```

Writes `report.csv` and `receipt.json` (HTTP status, `credit_count`, SHA-256 of the response bytes; the key is never written).
Python 3.10+, standard library only. Tests: `python3 -m unittest discover -s tests -t .` (offline).

Exit rates: the rank band x ranking-age table published by Aktuari (`https://aktuari.sasateguh.com/jadual-hayat/#rank-bands`).
Design notes: `docs/decisions/`. Receipts of live calls: `docs/receipts/`.
