#!/usr/bin/env python3
"""Fetch the previous trading day's market closes and fill the `markets`
block of a per-day homepage JSON (see tools/build-homepage-v3.py).

Usage:
    python3 tools/fetch-markets.py ~/workspace/techbriefing/YYYY-MM-DD-homepage.json

The run pre-fills `markets.movers` in the JSON (each mover: symbol, name,
href to the day's post anchor, why — one short phrase tied to the story).
This script fills in the numbers: the three indexes (Nasdaq Composite,
S&P 500, Dow) plus each mover's price and day change, and the label
("<Weekday>'s close", as_of "<Mon> <D>").

Data: Yahoo Finance chart API (no key). It returns the last 5 daily bars;
the script takes the latest bar dated BEFORE today (ET) — at the 5:00 AM
run that is the previous trading day's close — and computes the change
against the bar before it. Holidays and weekends fall out naturally:
the latest bar before today is the last close, whenever it was.

Failure mode: on ANY fetch or parse error this script exits non-zero and
leaves the JSON untouched. The homepage builder then renders NO Markets
section (it skips the section when `markets` is absent). A missing section
is the correct failure — never a stale or invented number. If Yahoo ever
blocks this endpoint, the fallback is recording the closes from the
morning's outlet reporting (Reuters/AP close stories), by hand, in the
same JSON shape.
"""
import datetime
import json
import os
import sys
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
INDEXES = [("^IXIC", "Nasdaq Composite", "NASDAQ"),
           ("^GSPC", "S&P 500", "S&P 500"),
           ("^DJI", "Dow Jones", "DOW")]


def fetch_bars(symbol):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{symbol}?range=5d&interval=1d")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as resp:
        payload = json.load(resp)
    result = payload["chart"]["result"][0]
    stamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]
    et = datetime.timezone(datetime.timedelta(hours=-5))
    bars = []
    for stamp, close in zip(stamps, closes):
        if close is None:
            continue
        day = datetime.datetime.fromtimestamp(stamp, et).date()
        bars.append((day, close))
    return bars


def prev_close_bars(symbol):
    bars = fetch_bars(symbol)
    today = datetime.date.today()
    past = [b for b in bars if b[0] < today]
    if len(past) < 2:
        raise ValueError(f"{symbol}: not enough completed sessions "
                         f"before today ({len(past)} bars)")
    return past[-2], past[-1]


def fmt_value(v):
    return f"{v:,.2f}"


def fmt_change(pct):
    return f"{pct:+.2f}%"


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    data = json.load(open(path, encoding="utf-8"))
    markets = data.get("markets") or {}
    movers = markets.get("movers") or []

    symbols = [s for s, _, _ in INDEXES] + [m["symbol"] for m in movers]
    fetched = {}
    for symbol in symbols:
        prev, last = prev_close_bars(symbol)
        pct = (last[1] - prev[1]) / prev[1] * 100
        fetched[symbol] = (last[0], last[1], pct)

    # The label comes from the index bars (all share the same session).
    session_date = fetched["^IXIC"][0]
    label = session_date.strftime("%A") + "'s close"
    as_of = session_date.strftime("%b %-d")

    indexes = []
    for symbol, name, short in INDEXES:
        _, value, pct = fetched[symbol]
        indexes.append({"name": name, "short": short,
                        "value": fmt_value(value),
                        "change": fmt_change(pct)})
    filled_movers = []
    for m in movers:
        _, value, pct = fetched[m["symbol"]]
        filled_movers.append({**m, "value": f"${value:,.2f}",
                              "change": fmt_change(pct)})

    data["markets"] = {"label": label, "as_of": as_of,
                       "source": "Yahoo Finance",
                       "indexes": indexes, "movers": filled_movers}
    tmp = path + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"))
    os.replace(tmp, path)
    print(f"markets filled: {label} {as_of} — "
          + ", ".join(f"{i['short']} {i['value']} ({i['change']})"
                      for i in indexes))
    for m in filled_movers:
        print(f"  mover {m['symbol']}: {m['value']} ({m['change']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
