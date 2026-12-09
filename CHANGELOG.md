# Changelog

## 0.1.0 — 2026-12-09

- One live `GET /v1/cryptocurrency/listings/latest` call (top 1,000, USD) per run, with a receipt: URL without the key,
  HTTP status, `credit_count`, timestamp, elapsed ms and the SHA-256 of the response bytes.
- Each coin placed in its rank band x ranking-age cell, with the published 12-month exit rate, its 95% interval, the number
  of coins behind it, and the rate and distance of the next rank band down.
- `report.csv` and a single-file `report.html` (sortable, filters, EN/BM, card layout on phones).
- Watchlist of up to 20 symbols, last-run state, `alerts.json` for moves into a higher-rate cell or out of the top 1,000,
  and `--fail-on-alert` (exit code 3).
- `--offline DIR` replays a recorded run without a key; `examples/` holds the output of a real live run, including one
  real alert.
- Offline unit tests against a local `http.server`.
