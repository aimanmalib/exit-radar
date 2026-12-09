# 0002 — Watchlist, last-run state and alerts

Date: 2026-12-09 · Status: accepted

## Decision

1. A watchlist is at most `watch.max_symbols` (20) symbols, from `--watch BTC,ETH`, `--watchlist FILE`, or `watchlist.txt` when
   present (one symbol per line, `#` comments). More than the limit is an input error (exit 2) before any network call.
2. A symbol shared by several coins resolves to the coin the previous run tracked (same CoinMarketCap id) when it is still listed,
   otherwise to the best rank; `watchlist.json` marks it `ambiguous` and lists the other ids. Only the chosen coin is `watched=yes`
   in `report.csv`.
3. After each run the watched coins (id, rank, ranking age, cell, published rate) are written to `state/last-run.json`
   (`paths.state` + `paths.state_file`, env `EXIT_RADAR_STATE`; atomic replace). The next run compares against it.
4. Two events only, both in `alerts.json` (always written; `[]` when nothing happened):
   - `higher_rate_cell`: the coin is in a different rank x age cell and its published rate is higher than before by more than
     `alert.min_rise_pp` percentage points (default 0). Lower-rate moves and cells without a published rate raise nothing.
   - `left_top_1000`: the coin's id is not in this listings response. Its real rank is unknown, so it is placed in the band just
     below the listing limit (`cmc.params.limit` + 1) at its aged ranking age, and `rate_is_lower_bound` is `true`.
   The first run with an empty state has no alerts (`report.html` says so).
5. `--fail-on-alert` exits 3 when `alerts.json` is not empty, so a cron job or CI step can react without parsing JSON.
6. `report.html` is one file built from `exit_radar/templates/report.html`: inline CSS/JS, no CDN, data embedded as JSON with
   `<`, `>`, `&` escaped. Both languages' `report` text from `locales/*.json` is embedded and switched in place (EN/BM buttons).
   The table follows the W3C APG sortable-table pattern (buttons in `th`, one `aria-sort`); below 640 px rows become cards and a
   "Sort by" select replaces the hidden header. Colour steps for rates and the "close to next band" distance are in
   `config.json` `report`.

## Why

A trader cares about the moment a coin crosses a band edge, not about the table itself; the state file makes that a diff between
two real calls instead of a forecast. Keeping the state per watched coin (≤ 20) keeps it small and readable.

## Way back

Delete `state/last-run.json` to restart alerting from the next run. Setting `alert.min_rise_pp` very high silences
`higher_rate_cell`; removing the watchlist removes alerts entirely while the CSV/HTML report keeps working.
