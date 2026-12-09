"""Watchlist input: --watch BTC,ETH or a file (one symbol per line, '#' comments). Limit from config watch.max_symbols."""

from pathlib import Path


class WatchError(Exception):
    def __init__(self, n, limit):
        super().__init__(f"{n} > {limit}")
        self.n, self.limit = n, limit


def parse(watch=None, file=None, limit=20):
    symbols = []
    if watch:
        symbols += [s for s in watch.replace(" ", ",").split(",")]
    if file and Path(file).exists():
        for line in Path(file).read_text(encoding="utf-8").splitlines():
            symbols.append(line.split("#", 1)[0])
    out = []
    for s in symbols:
        s = s.strip().upper()
        if s and s not in out:
            out.append(s)
    if len(out) > int(limit):
        raise WatchError(len(out), limit)
    return out
