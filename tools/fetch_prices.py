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

# Funds whose daily close goes into prices.json (app symbol -> Yahoo symbol).
FUNDS = {"CGL": "CGL.TO", "CGL.C": "CGL-C.TO"}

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
    dates, gc, sc, gu = [], [], [], []
    last_fx = None
    for d in sorted(set(g) & set(s)):
        last_fx = fx.get(d, last_fx)
        if last_fx is None:
            continue
        dates.append(d)
        gc.append(round(g[d] * last_fx, 2))
        gu.append(round(g[d], 2))
        sc.append(round(s[d] * last_fx, 3))
    if len(dates) < 50:
        raise SystemExit(f"only {len(dates)} days fetched; not writing")
    funds = {}
    for sym, ysym in FUNDS.items():
        try:
            c = series(ysym, max(start, dt.date(2026, 1, 1)))
            funds[sym] = {"yahoo": ysym, "dates": sorted(c), "close": [round(c[d], 3) for d in sorted(c)]}
        except Exception as e:  # a missing fund never blocks the metal history
            print(f"{ysym}: {e}", file=sys.stderr)
    ref = None   # live spot gold (USD) at the moment the fund prices were taken: the app moves them with spot from here
    try:
        req = urllib.request.Request("https://api.gold-api.com/price/XAU", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            ref = round(float(json.load(r)["price"]), 2)
    except Exception as e:
        print(f"gold-api: {e}", file=sys.stderr)
    with open(OUT, "w") as f:
        json.dump({"source": "Yahoo Finance GC=F, SI=F, CAD=X (daily close, CAD/oz)",
                   "updated": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
                   "dates": dates, "gold": gc, "silver": sc, "gold_usd": gu, "funds": funds, "fund_ref_gold_usd": ref}, f, separators=(",", ":"))
    for sym, v in funds.items():
        print(f"{sym}: {len(v['dates'])} closes, last {v['dates'][-1]} C${v['close'][-1]}")
    print(f"{len(dates)} days {dates[0]}..{dates[-1]}  last gold C${gc[-1]:,.2f}  silver C${sc[-1]:,.2f}")


if __name__ == "__main__":
    main()
