<p align="center"><img src="docs/img/logo.svg" width="112" height="112" alt="Exit Radar"></p>

<h1 align="center">Exit Radar</h1>

<p align="center"><img src="https://img.shields.io/badge/licence-MIT-12261F" alt="Licence: MIT"> <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-12261F" alt="Python 3.10+, standard library only"> <img src="https://img.shields.io/badge/CoinMarketCap-listings%2Flatest-E8A23A" alt="CoinMarketCap listings/latest"></p>

<p align="center"><b>Today's CoinMarketCap rank, next to the base rate behind it.</b> · <i>Rank CoinMarketCap hari ini, di sebelah kadar asasnya.</i><br>
<a href="#try-it-in-60-seconds">Try it</a> · <a href="#evidence-of-a-real-call">Evidence of a real call</a> · <a href="examples/">Demo output from a real run</a> · <a href="README.ms.md">Bahasa Melayu</a><br>
Built in Malaysia by <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

Exit Radar makes one live CoinMarketCap call for the top 1,000 coins. Each coin gets its base rate: the share of coins at
the same rank band and age that left the ranking within 12 months.

![Exit Radar report: watchlist cards with each coin's 12-month exit rate, ranks to the next band, and one alert](docs/img/report-desktop.png)

It also shows how many ranks each coin is from a band with a different rate. Base rates, not a forecast or advice.

**Track:** Markets and Trading Tools · Python 3.10+, standard library only, no dependencies · MIT

## Why

A trader sees a coin slip from rank 98 to 104 and reads it as noise. The history says otherwise. Of coins ranked #1 to #100
that had been ranked for 12 to 23 months, 1.3% left the ranking within the next 12 months. At the same age in #101 to #500 it
was 9.6%, about seven times as many. Official Trump sat at #99 in the run below, 22 months into its ranking: two ranks from
that line.

Exit Radar takes today's ranks from CoinMarketCap and shows which coins sit close to a line like that, and alerts when a coin
on your watchlist crosses into a cell with a higher rate.

## Try it in 60 seconds

No key needed. This replays the recorded live run in `examples/offline/` (no network call to CoinMarketCap):

```bash
git clone https://github.com/aimanmalib/exit-radar && cd exit-radar
python3 -m exit_radar --offline examples/offline --out out/demo
# open out/demo/report.html
```

With your own CoinMarketCap key (the free Basic plan is enough for this endpoint):

```bash
export CMC_API_KEY=...            # sent only as the X-CMC_PRO_API_KEY header, never written to disk
python3 -m exit_radar --watch BTC,ETH,SOL --out out/live
python3 -m exit_radar --watchlist examples/watchlist.txt --fail-on-alert   # exit code 3 when there is an alert
```

Each run writes to the output folder:

<p align="center"><img src="docs/img/report-iphone.png" width="300" alt="The same report on an iPhone: one card per coin with rank, rate and ranks to the next band"></p>

| File | What it holds |
|---|---|
| `report.html` | One file, no CDN. Sortable table (rank, 7-day change, volume, exit rate, ranks to next band), filters (search, rank band, age band, minimum rate, gainers or losers, minimum volume, watchlist only, close to the next band), EN/BM switch, card layout on phones |
| `report.csv` | One row per coin: `rank, symbol, name, cmc_id, price_usd, percent_change_24h, percent_change_7d, volume_24h_usd, market_cap_usd, first_ranked_month, age_months, rank_band, age_band, exit_rate_12m_pct, exit_rate_low95_pct, exit_rate_high95_pct, cell_assets, next_band_rate_pct, ranks_to_next_band, watched` |
| `watchlist.json` | Up to 20 symbols with their cell and rate. When two coins share a symbol, the best-ranked one is used and marked `ambiguous` |
| `alerts.json` | Watchlist coins that moved into a cell with a higher rate since the last run, or left the top 1,000. `[]` when there are none |
| `receipt.json` | The call: URL (no key), a `curl` line that names `$CMC_API_KEY`, HTTP status, `credit_count`, timestamp, elapsed ms, SHA-256 of the response bytes |

The previous run is kept in `state/last-run.json`, so alerts compare run to run. Settings (endpoint, limit, cache time, the
20-symbol limit, the minimum rise for an alert) live in `exit_radar/config.json`; text lives in `exit_radar/locales/`. Use `--lang ms`
for Malay messages.

## Submission checklist

| Required item | Where |
|---|---|
| Public GitHub repository | this repository |
| Working demo | `--offline examples/offline` above runs without a key; `examples/` is the output of a real run; [87-second demo video](https://youtu.be/S6-Ka4ekGi8) |
| X post with the submission link, the video and #BuildwithCMC | its URL is in the submission form |
| CoinMarketCap endpoint named | [CoinMarketCap endpoint used](#coinmarketcap-endpoint-used) |
| Evidence of a real API call, code and response | [Evidence of a real call](#evidence-of-a-real-call) |
| What the API made possible and where it got in the way | [What the CMC API made possible, and where it got in the way](#what-the-cmc-api-made-possible-and-where-it-got-in-the-way) |
| One track | Markets and Trading Tools |

## CoinMarketCap endpoint used

One call per live run, nothing else:

```
GET https://pro-api.coinmarketcap.com/v1/cryptocurrency/listings/latest?start=1&limit=1000&convert=USD&sort=market_cap
Header: X-CMC_PRO_API_KEY: $CMC_API_KEY
```

Fields read from each row: `id`, `name`, `symbol`, `cmc_rank`, and from `quote.USD`: `price`, `volume_24h`,
`percent_change_24h`, `percent_change_7d`, `market_cap`. From `status`: `timestamp` and `credit_count` for the receipt.
The docs price this call at 1 credit per 200 coins, so 5 credits for 1,000; both live runs here were charged 4
(`credit_count` 4).

## Evidence of a real call

The code that makes the call (`exit_radar/cmc.py`, with the HTTP helper in `exit_radar/net.py`):

```python
def fetch(cfg, key):
    c = cfg["cmc"]
    u = url(cfg)
    headers = {c["key_header"]: key, "Accept": "application/json", "User-Agent": cfg["http"]["user_agent"]}
    try:
        code, raw, elapsed = net.get(u, headers, float(c["timeout_seconds"]), int(c["max_bytes"]))
    except (OSError, net.TooLarge) as e:
        raise CmcError("unreachable", detail=type(e).__name__) from None
    body = _parse(raw)
    receipt = _receipt(cfg, u, code, raw, elapsed, body, "live")
    ...
```

The response of the second live run, 2026-12-09 12:41 UTC (`status` and the first row, quote trimmed to the fields used):

```json
{"status": {"timestamp": "2026-12-09T12:41:07.265Z", "error_code": 0, "error_message": null,
            "elapsed": 104, "credit_count": 4, "total_count": 7756, "notice": null},
 "data": [{"id": 1, "name": "Bitcoin", "symbol": "BTC", "slug": "bitcoin", "cmc_rank": 1,
           "date_added": "2010-07-13T00:00:00.000Z", "last_updated": "2026-12-09T12:41:03.024Z",
           "quote": {"USD": {"price": 49277.44280686583, "volume_24h": 28105686177.85138,
                             "percent_change_24h": 3.25141919046, "percent_change_7d": -17.776872663991,
                             "market_cap": 991458453465.9299}}}, "..."]}
```

Its receipt, [`examples/receipt.json`](examples/receipt.json):

| | |
|---|---|
| HTTP status | 200 |
| `credit_count` | 4 |
| Rows | 1,000 |
| Response size | 1,339,052 bytes, 737 ms |
| SHA-256 of the response bytes | `801974eb2533a073e7833551249fb836e1f0fdcfcba8abae590dfb5c927fe0a0` |

The exact response bytes are in `examples/offline/listings.json.gz`. Check them yourself:

```bash
gunzip -c examples/offline/listings.json.gz | sha256sum     # 801974eb...e0a0
```

`examples/offline/listings.json` is a readable excerpt of the same response with only the fields above
(why: [docs/decisions/0003-recording-format.md](docs/decisions/0003-recording-format.md)). Receipts of both live runs are
in [`docs/receipts/`](docs/receipts/).

## A real alert from two live runs

The example watchlist ([`examples/watchlist.txt`](examples/watchlist.txt)) holds BTC and ETH plus every coin that sat within
5 ranks of the #100, #500 or #1,000 line in the first live run (11:32 UTC). In the second run (12:41 UTC), one of them had moved:

```json
{"symbol": "ELA", "cmc_id": 2492, "kind": "left_top_1000",
 "rank_before": 998, "rank_now": null, "age_before": 106, "age_now": 106,
 "from_cell": "501-1000 x 48+", "from_rate_pct": 6.1,
 "to_cell": "1001-2500 x 48+", "to_rate_pct": 16.0, "rate_is_lower_bound": true}
```

Elastos was #998 at 11:32 and outside the top 1,000 an hour later. Coins ranked #501 to #1,000 with 48 months or more of
ranking history left within 12 months 6.1% of the time; in #1,001 to #2,500, 16%. Its exact rank is unknown (the call
covers the top 1,000), so the new rate is marked "at least". This is `examples/alerts.json` as written by the run.

Other coins on that watchlist, from the same run (`examples/watchlist.json`):

| Coin | Rank | Ranked for | Rate now | Ranks to next band | Rate there |
|---|---|---|---|---|---|
| Falcon Finance (FF) | #100 | 14 months | 1.3% | 1 | 9.6% |
| Official Trump (`TRUMP`) | #99 | 22 months | 1.3% | 2 | 9.6% |
| Hamster Kombat (`HMSTR`) | #1,000 | 26 months | 8.5% | 1 | 19% |
| Cluster Protocol (CP) | #999 | 2 months | 12% | 2 | 16% |
| MEET48 (IDOL) | #492 | 17 months | 9.6% | 9 | 8.8% |

The next band is not always worse: for IDOL, falling below #500 at 12 to 23 months moves it to a lower rate.

## The rate table

12-month exit rate by rank band and ranking age, as published on 2026-12-08 (95% interval and number of distinct coins are
in the CSV and the report):

| Rank band | 0–11 months | 12–23 months | 24–47 months | 48+ months |
|---|---|---|---|---|
| #1–#100 | 4.8% | 1.3% | 1.0% | 0.7% |
| #101–#500 | 14% | 9.6% | 4.9% | 1.2% |
| #501–#1,000 | 12% | 8.8% | 8.5% | 6.1% |
| #1,001–#2,500 | 16% | 21% | 19% | 16% |

"Ranking age" is the number of months since a coin first appeared in CoinMarketCap's monthly ranking. "Exit" means it was
not in the ranking 12 months later. A cell with too few coins is written as `too few`, never guessed.

## What the CMC API made possible, and where it got in the way

**Made possible.** One `listings/latest` call returns 1,000 coins with rank, price, 24-hour and 7-day change, volume and
market cap: everything a screener needs, in 737 ms, for 4 credits. Every response carries `status.credit_count` and
`status.timestamp`, so each report has a receipt anyone can check. That is why Exit Radar can be a single call: no paging and
no second endpoint.

**Got in the way.**
- `listings/latest` has no ranking age. `date_added` is the date CoinMarketCap added the coin, not when it first ranked:
  Bitcoin's is 2010-07-13, while the monthly ranking starts in May 2013. So the first ranked month comes from a published
  index built from `listings/historical`, read by `exit_radar/aktuari.py`.
- Symbols are not unique. In this run two coins in the top 1,000 answered to `MASK`; a watchlist by symbol has to choose, so
  Exit Radar takes the best-ranked one and marks it `ambiguous` (use the CoinMarketCap id to be exact).
- A coin that drops below the limit simply disappears from the response, with no rank. The alert can say it left the top 1,000
  but not where it went.
- The docs give 1 credit per 200 coins (5 for this call); both runs reported 4. The receipt records what was charged.

## Where the rates come from

The rates and the ranking-age index are published by Aktuari, my other project, at
[aktuari.sasateguh.com](https://aktuari.sasateguh.com/jadual-hayat/#rank-bands). It follows every coin in and out of
CoinMarketCap's monthly ranking since May 2013 (from `listings/historical`). Exit Radar does not recompute that table: it reads
the `client-data` block of `/aset/` and the life index files it points to, caches them in `~/.cache/exit-radar/` (the page for 24 hours, the index files by version),
and joins them to today's live ranks. Band edges come from that data, not from the code. The recorded copy used by
`--offline` is in `examples/offline/aktuari/`.



## Limits

- A base rate describes coins like this one in the past. It is not a forecast for this coin and not trading advice.
  Leaving the ranking is not the same as failing.
- The rates are as fresh as the published table (the date is in the report footer and `receipt.json`); the ranks are as
  fresh as the call.
- One call covers the top 1,000. A coin below that has no rank in the response, so its alert gives a lower bound.
- Watchlists work by symbol. Where a symbol is shared, the best-ranked coin is used and marked `ambiguous`.

## Key safety

- The key is read from `$CMC_API_KEY` and sent only as the `X-CMC_PRO_API_KEY` header to `pro-api.coinmarketcap.com`.
- It is never printed or written: receipts, CSV, HTML and logs name the variable, not the value. Error text from
  CoinMarketCap is masked if it ever contains the key. The tests check this.
- With no key and no `--offline`, Exit Radar exits with code 2 and makes no network call.

See [SECURITY.md](SECURITY.md).

## How it is built

`exit_radar/` is about 820 lines of Python standard library: `cmc.py` (the call and the receipt), `aktuari.py` (table and
index, cached), `model.py` (cell lookup), `watch.py` (watchlist, last-run state, alerts), `report.py` and `report_html.py`.
Tests run offline against a local `http.server` that serves fixture CMC and Aktuari responses:

```bash
python3 -m unittest discover -s tests -t .
```

Design decisions, each with a way back: [`docs/decisions/`](docs/decisions/). Changes: [CHANGELOG.md](CHANGELOG.md).

## Data and licence

Code: MIT ([LICENSE](LICENSE)). Data: the CoinMarketCap API (live ranks) and the rank-band table and ranking-age index
published by Aktuari (derived from the CoinMarketCap API); each report carries the date of both. Not investment advice.

## Work with Sasa Teguh

I built this project. I run [Sasa Teguh](https://sasateguh.com), a studio in Malaysia that builds websites found on Google and in AI answers, and sets up systems like this one for businesses.

[Book a call](https://sasateguh.com/book) · hello@sasateguh.com · [More from Sasa Teguh](https://github.com/sasateguh)
