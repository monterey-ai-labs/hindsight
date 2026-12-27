"""The three rules on the page, from raw prices to ../data.json.

1. Own the five biggest companies still run by their founder.    2010 on, from this project's table
2. Double the Nasdaq while the S&P 500 is rising, else T-bills.  2006 on, real prices of the QLD fund
3. Triple the market while the S&P 500 is rising, else T-bills.  1929 on, worked out from daily returns

"Rising" means the S&P 500 closed 2% above its average of the past 200 days, until it closes 2% below. Trades happen a
day after the signal, at the close, and cost 0.1% (0.2% for single stocks). A tripled fund pays interest on what it
borrows, 0.5% a year on top of that, and a 0.95% fee.
"""
import collections
import datetime as dt
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

from founders import FOUNDERS
from hindsight import market

AGENT = {"User-Agent": "stock-research-tool/1.0"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=90) as r:
        return r.read()


def prices(symbol):
    """Daily closes from Yahoo, with dividends and splits worked in where it has them."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(symbol)}?period1=-1500000000&period2=4000000000&interval=1d"
    r = json.loads(fetch(url))["chart"]["result"][0]
    close = r["indicators"].get("adjclose", [{}])[0].get("adjclose") or r["indicators"]["quote"][0]["close"]
    return {str((dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date()): p for t, p in zip(r["timestamp"], close) if p}


def french():
    """Daily returns of the whole US market and of T-bills since 1926, from Ken French's data library."""
    z = zipfile.ZipFile(io.BytesIO(fetch("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip")))
    days, whole, bills = [], [], []
    for line in z.read(z.namelist()[0]).decode("latin1").splitlines():
        p = [x.strip() for x in line.split(",")]
        if re.fullmatch(r"\d{8}", p[0]):
            days.append(f"{p[0][:4]}-{p[0][4:6]}-{p[0][6:]}")
            bills.append(float(p[4]) / 100)
            whole.append(float(p[1]) / 100 + bills[-1])
    return days, whole, dict(zip(days, bills))


def rising(index, n=200, band=0.02):
    days = sorted(index)
    p = np.array([index[d] for d in days])
    total = np.cumsum(np.r_[0, p])
    out, on = {}, False
    for i in range(n - 1, len(p)):
        average = (total[i + 1] - total[i + 1 - n]) / n
        on = True if p[i] > average * (1 + band) else False if p[i] < average * (1 - band) else on
        out[days[i]] = on
    return out


def switch(days, inside, bills, signal, cost):
    """Daily returns: `inside` while rising, T-bills otherwise, acting at the close a day after the signal."""
    known, on = [], False
    for d in days:
        on = signal.get(d, on)
        known.append(on)
    out, before, rate = {}, False, 0.0
    for i in range(2, len(days)):
        rate = bills.get(days[i], rate)
        now = known[i - 2]
        out[days[i]] = (inside[i] if now else rate) - (cost if now != before else 0)
        before = now
    return out


def by_month(daily):
    g = collections.defaultdict(lambda: 1.0)
    for d, r in daily.items():
        g[d[:7]] *= 1 + r
    return {m: v - 1 for m, v in g.items()}


def changes(p):
    days = sorted(p)
    return {b: p[b] / p[a] - 1 for a, b in zip(days, days[1:])}


def five(m, n=5, cost=0.002):
    """Equal parts of the n largest founder-run companies, checked every month."""
    ticker, month = np.char.array(m.ticker.astype(str)), m.labels[m.month]
    led = np.zeros(len(ticker), bool)
    for names, _, a, b in FOUNDERS:
        led |= np.isin(ticker, names.split()) & (month >= a[:7]) & (month < (b[:7] or "9999"))
    led &= np.nan_to_num(m.cap) > 0
    out, old, held = {}, {}, []
    for k, label in enumerate(m.labels[:-1]):
        rows = np.flatnonzero(led & (m.month == k))
        rows = rows[np.argsort(-m.cap[rows])][:n]
        new = {m.company[r]: 1 / len(rows) for r in rows}
        traded = sum(abs(new.get(c, 0) - old.get(c, 0)) for c in new.keys() | old.keys())
        x = np.nan_to_num(m.ret[rows])
        out[str(m.labels[k + 1])] = float(x.mean() - traded * cost)
        old = {m.company[r]: (1 + v) / (len(rows) * (1 + x.mean())) for r, v in zip(rows, x)}
    rows = np.flatnonzero(led & (m.month == len(m.labels) - 1))
    return out, [str(ticker[r]) for r in rows[np.argsort(-m.cap[rows])][:n]]


def idea(name, rule, mine, index, start, now, how):
    months = [m for m in sorted(mine) if m > start and m in index]
    return {"name": name, "rule": rule, "start": start, "every": 12, "dates": months, "mine": [round(mine[m], 5) for m in months], "index": [round(index[m], 5) for m in months], "now": now, "how": how}


if __name__ == "__main__":
    days, whole, bills = french()
    level = prices("^GSPC")
    signal = rising(level)
    sp = by_month(changes(prices("^SP500TR")))
    q = prices("QLD")
    qd = sorted(q)
    double = by_month(switch(qd, [0] + [q[b] / q[a] - 1 for a, b in zip(qd, qd[1:])], bills, signal, 0.001))
    triple = by_month(switch(days, [3 * r - 2 * (bills[d] + 0.005 / 252) - 0.0095 / 252 for d, r in zip(days, whole)], bills, signal, 0.003))
    founders, names = five(market(sys.argv[1] if len(sys.argv) > 1 else None))
    today = sorted(signal)
    since = next(d for d, e in zip(reversed(today), reversed(today[:-1])) if signal[d] != signal[e])
    nice = lambda d: f"{dt.date.fromisoformat(d):%B} {int(d[8:])}"
    state = ("Right now:", f"{'in the fund' if signal[today[-1]] else 'out, in Treasury bills,'} since {nice(since)}, as of {nice(today[-1])}.")
    json.dump({"names": names, "state": state, "ideas": [
        idea("Founders", "", founders, sp, "2010-01", None, []), idea("Nasdaq", "", double, sp, "2006-06", None, []), idea("Market", "", triple, by_month(dict(zip(days, whole))), "1928-12", None, [])]}, open("best.json", "w"))
    for i in json.load(open("best.json"))["ideas"]:
        a, b = (np.prod(1 + np.array(i[k])) for k in ("mine", "index"))
        y = len(i["dates"]) / 12
        print(f"{i['name']:9}{i['dates'][0]} to {i['dates'][-1]}  {a ** (1 / y) - 1:6.1%} a year against {b ** (1 / y) - 1:.1%}; $1 became ${a:,.1f} against ${b:,.1f}")
    print(names, state)
