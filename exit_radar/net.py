"""Small stdlib HTTP GET with a byte cap. Returns raw bytes so receipts can hash exactly what arrived."""

import time
import urllib.error
import urllib.request


class TooLarge(Exception):
    pass


def get(url, headers, timeout, max_bytes):
    """(http_status, raw_bytes, elapsed_ms). HTTP error statuses still return their body."""
    req = urllib.request.Request(url, headers=headers)
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, raw = r.status, r.read(max_bytes + 1)
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise TooLarge(f"more than {max_bytes} bytes from {url.split('?')[0]}")
    return code, raw, round((time.monotonic() - t0) * 1000)
