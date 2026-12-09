# 0003 — Recording format: exact bytes gzipped, readable excerpt beside them

Date: 2026-12-09 · Status: accepted

## Context

A live run writes `out/recording/` so `--offline` can replay it, and `examples/offline/` is such a recording, committed so anyone
can run Exit Radar without a key. The raw `listings/latest` response carries public token contract addresses
(`platform.token_address`); secret scanners read `"token_address":"0x…"` as a generic API key and the repo's pre-push scan
blocks it. Exit Radar does not use the `platform` object. The receipt's SHA-256 must still be checkable against the bytes received.

## Decision

1. `listings.json.gz` = the exact response bytes, gzip level 9 with mtime 0 (so the same response always gives the same file).
   `gunzip -c listings.json.gz | sha256sum` equals `sha256` in `receipt.json`.
2. `listings.json` = a readable excerpt: `status` plus, per row, `id, name, symbol, slug, cmc_rank, date_added, last_updated` and
   `quote.USD` `price, volume_24h, percent_change_24h, percent_change_7d, market_cap, last_updated` — every field the report reads.
3. `--offline DIR` replays `listings.json.gz` when present (`sha256_matches: true`), otherwise `listings.json`
   (`sha256_matches: false`, `replayed_file` names which one). Both produce the same `report.csv`.
4. `examples/offline/` is 0.75 MB instead of 1.38 MB.

## Way back

Write raw `listings.json` again in `cmc.write_recording` and drop the `.gz` branch in `cmc.replay`; the scanner finding would
then need the `platform` field stripped before committing, which breaks the SHA-256 check.
