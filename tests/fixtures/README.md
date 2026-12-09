# Test fixtures (offline)

- `run/listings.json` — a CoinMarketCap `GET /v1/cryptocurrency/listings/latest` response in the documented shape, cut to
  8 made-up coins placed on band edges (ranks 100/101, 500/501, 999/1000; ages 11/12, 47/48; one id never ranked monthly).
- `run/aktuari/client-data.json` — the `client-data` block of `https://aktuari.sasateguh.com/aset/` (published 2026-12-08),
  trimmed to the keys Exit Radar reads (`bands`, `life`, `bucket`, `date`).
- `run/aktuari/hayat/*.json` — life-index buckets in the published row format
  `[id, first "YYYY-MM", last "YYYY-MM", months_ranked, "now"|"gone", flag]`, rows made up for the coins above.

`python3 -m exit_radar --offline tests/fixtures/run` replays them without a key or a network call.
