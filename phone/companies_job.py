"""Builds companies.json: the last report of QQQ's ten biggest companies, read from their SEC filings. No hand-typed numbers.
    python phone/companies_job.py site/companies.json [previous.json]
GitHub runs it twice every weekday (.github/workflows/phone.yml) and publishes the file next to the iPhone app; both apps read it from there.

  when they reported   the 8-K with item 2.02 (results of operations): the minute the SEC accepted it
  sales, profit        XBRL facts of the 10-Q or 10-K, the quarter against the same quarter a year before. A fourth quarter is the year minus nine months.
  next report          last year's report for that quarter plus 52 weeks, marked as an estimate
  which ten            Nasdaq's member list and market values (the index's own weight rule); if Nasdaq does not answer, the last known ten"""
from __future__ import annotations
import json
import os
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
CONTACT = os.environ.get("SEC_CONTACT", "").strip()          # the SEC only answers tools that give a contact email (sec.gov/developer)
UA = {"User-Agent": f"Q DATA {CONTACT}", "Accept": "application/json"}
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
           "Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9", "Origin": "https://www.nasdaq.com", "Referer": "https://www.nasdaq.com/"}
START = {"AAPL": ("Apple", .0749, 320193), "NVDA": ("Nvidia", .0515, 1045810), "MSFT": ("Microsoft", .0513, 789019), "GOOGL": ("Alphabet", .0497, 1652044),
         "AMZN": ("Amazon", .0439, 1018724), "AVGO": ("Broadcom", .0431, 1730168), "MU": ("Micron", .0366, 723125), "AMD": ("AMD", .0364, 2488), "META": ("Meta", .036, 1326801),
         "TSLA": ("Tesla", .0349, 1318605)}                       # weight: fund holdings of 2026-12-21; last: the company's SEC number
SALES = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet")
PROFIT = (("OperatingIncomeLoss", "Operating profit"), ("NetIncomeLoss", "Net profit"))


def fetch(url, headers=UA):
    tries = 1 if headers is BROWSER else 3
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as r:
                return json.loads(r.read())
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def quarters(facts, tag):
    """{quarter end: value}, single quarters only. Later filings replace earlier ones."""
    span = {}
    for x in sorted(((facts.get("us-gaap") or {}).get(tag) or {}).get("units", {}).get("USD", []), key=lambda x: x["filed"]):
        if x.get("start") and x.get("form", "").startswith(("10-Q", "10-K")):
            span[(date.fromisoformat(x["start"]), date.fromisoformat(x["end"]))] = x["val"]
    out = {e: v for (s, e), v in span.items() if 80 <= (e - s).days <= 105}
    for (s, e), v in span.items():
        if 350 <= (e - s).days <= 378 and e not in out:
            nine = next((w for (s2, e2), w in span.items() if s2 == s and 255 <= (e2 - s2).days <= 290), None)
            if nine is not None:
                out[e] = v - nine
    return out


def year_before(q, end):
    e = min((d for d in q if 350 <= (end - d).days <= 380), key=lambda d: abs((end - d).days - 364), default=None)
    return q[e] if e else None


def reports(sub):
    """When results came out, newest first: 8-Ks with item 2.02."""
    r = sub["filings"]["recent"]
    return [datetime.fromisoformat(t.replace("Z", "+00:00")) for f, t, i in zip(r["form"], r["acceptanceDateTime"], r["items"]) if f == "8-K" and "2.02" in (i or "")]


def company(facts, sub, today):
    best = [(max(q), q[max(q)], q) for q in (quarters(facts, t) for t in SALES) if q]
    if not best:
        return None
    end = max(b[0] for b in best)
    _, sales, q = max((b for b in best if b[0] == end), key=lambda b: b[1])
    before = year_before(q, end)
    if (today - end).days > 200 or not before or before <= 0:
        return None
    out = {"quarter_end": end.isoformat(), "revenue_bn": round(sales / 1e9, 1), "growth": round(100 * (sales / before - 1)), "profit": None, "measure": None}
    for tag, name in PROFIT:
        p = quarters(facts, tag)
        if end in p and year_before(p, end):
            now, old = p[end], year_before(p, end)
            out.update(measure=name, profit_bn=round(now / 1e9, 1), up=now > old, profit=round(100 * (now / old - 1)) if old > 0 else None)
            break
    came = reports(sub)
    days = lambda t: (t.date() - end).days
    mine = [t for t in came if 5 <= days(t) <= 75]
    out["reported_at"] = min(mine).isoformat() if mine else None
    newer = [t for t in came if 80 < days(t) <= 170]                       # results are out, but the filing with the numbers is not in yet
    out["newer_at"] = min(newer).isoformat() if newer else None
    ago = [t for t in came if -285 <= days(t) <= -190]                     # last year's report for the quarter that comes next
    guess = min(ago).date() + timedelta(days=364) if ago else None
    out["next"] = guess.isoformat() if guess and guess >= today and not newer else None
    return out


def members(get, prev):
    try:
        from backend.services.earnings import CLASS_SHARES, ndx_weights
        rows = get("https://api.nasdaq.com/api/quote/list-type/nasdaq100", BROWSER)["data"]["data"]["rows"]
        w = ndx_weights(rows)
        if len(w) < 50:
            raise RuntimeError(f"{len(w)} members")
        got = {}
        for s, x in w.items():
            m = CLASS_SHARES.get(s, s)
            got.setdefault(m, [START.get(m, (w.get(m, x)["name"],))[0], 0.0])[1] += x["weight"]
        return got, datetime.now(timezone.utc).isoformat(timespec="seconds"), "Nasdaq"
    except Exception as e:
        print("Nasdaq did not answer:", str(e)[:120])
        if prev and prev.get("rows"):
            return {r["ticker"]: [r["name"], r["weight"] / 100] for r in prev["rows"]}, prev["weights_at"], prev.get("weights_from", "")
        return {s: [x[0], x[1]] for s, x in START.items()}, "2026-12-21T21:00:00+00:00", "QQQ holdings"


def build(path, prev=None, get=fetch, now=None):
    now = now or datetime.now(timezone.utc)
    who, at, src = members(get, prev)
    cik = {s: x[2] for s, x in START.items()}
    if set(who) - set(cik):                                                # only needed when a new name is in the list
        try:
            cik = {r["ticker"]: r["cik_str"] for r in get("https://www.sec.gov/files/company_tickers.json").values()}
        except Exception as e:
            print("SEC's ticker list did not answer:", str(e)[:100])
    rows = []
    for s, (name, w) in sorted(who.items(), key=lambda kv: -kv[1][1])[:10]:
        try:
            c = f"{cik[s]:010d}"
            r = company(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c}.json")["facts"], get(f"https://data.sec.gov/submissions/CIK{c}.json"), now.date())
        except Exception as e:
            r = None
            print("skipped", s, type(e).__name__, str(e)[:100])
        if get is fetch:
            time.sleep(0.3)
        if r:
            rows.append({"ticker": s, "name": name, "weight": round(100 * w, 2), **r})
            print(s, rows[-1])
    if len(rows) < 7:
        raise SystemExit(f"only {len(rows)} companies came back; the last good file stays")
    Path(path).write_text(json.dumps({"made_at": now.isoformat(timespec="seconds"), "weights_at": at, "weights_from": src, "rows": rows}, separators=(",", ":")))


if __name__ == "__main__":
    if "@" not in CONTACT:
        raise SystemExit("SEC_CONTACT is not set: add a contact email as a repository secret (Settings, Secrets and variables, Actions).")
    old = None
    if len(sys.argv) > 2:
        try:
            old = json.loads(Path(sys.argv[2]).read_text())
        except (OSError, ValueError):
            pass
    build(sys.argv[1], old)
