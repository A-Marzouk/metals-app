#!/usr/bin/env python3
"""Write app/prices.json: daily gold and silver closes in CAD per troy oz.

Source: Yahoo Finance chart API (COMEX front-month futures GC=F / SI=F, close to spot)
converted with the daily USD/CAD rate (CAD=X). Standard library only.
  python3 tools/fetch_prices.py [start-date]   # default 2024-01-01
"""
import datetime as dt
import json
import os
import sys
import urllib.request

OUT = os.environ.get("PRICES_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "prices.json")


def series(symbol, start):
    p1 = int(dt.datetime.combine(start, dt.time()).replace(tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
           f"?period1={p1}&period2={int(dt.datetime.now(dt.timezone.utc).timestamp())}&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)["chart"]["result"][0]
    out = {}
    for ts, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        if c:
            out[dt.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")] = c
    return out


def main():
    start = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date(2024, 1, 1)
    g, s, fx = series("GC=F", start), series("SI=F", start), series("CAD=X", start)
    dates, gc, sc = [], [], []
    last_fx = None
    for d in sorted(set(g) & set(s)):
        last_fx = fx.get(d, last_fx)
        if last_fx is None:
            continue
        dates.append(d)
        gc.append(round(g[d] * last_fx, 2))
        sc.append(round(s[d] * last_fx, 3))
    if len(dates) < 50:
        raise SystemExit(f"only {len(dates)} days fetched; not writing")
    with open(OUT, "w") as f:
        json.dump({"source": "Yahoo Finance GC=F, SI=F, CAD=X (daily close, CAD/oz)",
                   "updated": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
                   "dates": dates, "gold": gc, "silver": sc}, f, separators=(",", ":"))
    print(f"{len(dates)} days {dates[0]}..{dates[-1]}  last gold C${gc[-1]:,.2f}  silver C${sc[-1]:,.2f}")


if __name__ == "__main__":
    main()
