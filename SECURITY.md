# Security

- **API key.** Exit Radar reads the CoinMarketCap key from the environment variable named in `exit_radar/config.json`
  (`CMC_API_KEY`) and sends it only as the `X-CMC_PRO_API_KEY` request header to the CoinMarketCap base URL in the same file.
  The key is never printed and never written to the receipt, CSV, HTML, watchlist, alerts, state or cache files. Error text
  from CoinMarketCap is masked if it ever contains the key. Receipts show `$CMC_API_KEY`, the variable name.
- **Spending.** Each live run is exactly one request; CoinMarketCap reports its cost in `credit_count`, which the receipt keeps.
  Without a key (and without `--offline`), no request is made and the exit code is 2.
- **Network.** Besides that one call, Exit Radar only reads the public Aktuari pages named in `exit_radar/config.json`, with a
  timeout and a download size cap. Nothing is uploaded. `--offline` makes no network call at all.
- **Output.** `report.html` is one self-contained file with no external scripts; values from the API are escaped before they
  are written into it.

Found a problem? Open a private security advisory on the GitHub repository rather than a public issue.
