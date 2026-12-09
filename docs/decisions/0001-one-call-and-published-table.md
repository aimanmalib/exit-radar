# 0001 — One CoinMarketCap call per run, scored with the published rank-band table

Date: 2026-12-09 · Status: accepted

## Decision

1. Each live run makes exactly one CoinMarketCap call: `GET /v1/cryptocurrency/listings/latest?start=1&limit=1000&convert=USD&sort=market_cap`
   (endpoint, parameters, header name and key variable live in `exit_radar/config.json`). The key is read from `$CMC_API_KEY`
   and sent only as the `X-CMC_PRO_API_KEY` header.
2. Every run writes `receipt.json`: method, URL (no key), a `curl` line that names `$CMC_API_KEY`, HTTP status, `credit_count`
   and `timestamp` from CoinMarketCap's `status`, elapsed ms, byte count, row count and the SHA-256 of the raw response bytes.
   The same bytes are kept in `recording/listings.json`, so anyone can re-hash them.
3. Exit rates are not recomputed here. Exit Radar reads the rank-band x ranking-age table the Aktuari site publishes in the
   `client-data` block of `/aset/` (`bands.ranks`, `bands.ages`, `bands.cells` = rate %, 95 % low, 95 % high, distinct assets)
   and the life index it points to (`life.index`, first ranked month per CoinMarketCap id). Band edges come from that data.
4. Ranking age = whole months from the first month an id held a monthly rank to the month of CoinMarketCap's `status.timestamp`.
   An id that has never held a monthly rank is placed in the youngest age band and its `first_ranked_month` is empty.
   A cell the site leaves out (fewer than its minimum of distinct assets) is written as `too few`, never guessed.
5. `--offline DIR` replays a recording (`DIR/listings.json`, `DIR/receipt.json`, `DIR/aktuari/`) without a key or a network call,
   and checks the recorded SHA-256 against the bytes on disk.

## Measured

First live run, 2026-12-09T11:32:53Z: HTTP 200, 1,000 rows, `credit_count` 4, 1,337,399 bytes, 903 ms
(`docs/receipts/listings-latest-20261209T113253Z.json`). The documented cost is 1 credit per 200 assets; this call was billed 4.

## Why

- One call keeps a Basic-plan key well inside its limits and makes every report traceable to one receipt.
- Reading the published table keeps one source of truth for the rates; Exit Radar adds what the table cannot: today's rank,
  7-day move, volume and the distance to the next band.

## Way back

- Another endpoint or version (for example `/v3/...`): change `cmc.endpoint` in config; `cmc.rows()` reads the same fields.
- If the site's `client-data` shape changes, `aktuari.parse_page()` fails with a named missing key and the last cached copy is used;
  pin an older recording with `--offline` until the reader is updated.
