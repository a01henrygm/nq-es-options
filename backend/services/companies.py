"""The ten biggest companies in QQQ: what each said in its last report. Typed in from the companies' own releases (SEC 8-K exhibits), so it is
only as new as AS_OF: update it after each report. Weights: the fund's holdings on 2026-12-21. A next date marked est is not confirmed.

profit: the year-over-year change in the measure named beside it. Companies stress different ones, so compare the direction, not the size."""
from __future__ import annotations

AS_OF, WEIGHTS_AS_OF = "2026-12-24", "2026-12-21"
_K = ("ticker", "name", "weight", "reported", "revenue_bn", "growth", "profit", "measure", "note", "next", "next_order")
_R = [
    ("AAPL", "Apple", 7.49, "2026-11-02", 114.5, 12, 14, "EPS", "Record September quarter", "Jan 28 est", "2027-01-28"),
    ("NVDA", "Nvidia", 5.15, "2026-11-17", 115.8, 103, 105, "Net income", "Guides $130 billion next quarter", "Late Feb est", "2027-02-24"),
    ("MSFT", "Microsoft", 5.13, "2026-10-28", 92.3, 19, 21, "Operating profit", "Azure up 48%", "Jan 27 est", "2027-01-27"),
    ("GOOGL", "Alphabet", 4.97, "2026-10-28", 127.6, 25, 30, "Operating profit", "Cloud doubled, cash flow negative", "Feb 3 est", "2027-02-03"),
    ("AMZN", "Amazon", 4.39, "2026-10-29", 201.9, 12, 61, "Operating profit", "AWS up 39%, EPS missed", "Feb 4 est", "2027-02-04"),
    ("AVGO", "Broadcom", 4.31, "2026-12-09", 35.4, 97, 100, "Adjusted EPS", "AI chips up 245%", "Mar est", "2027-03-04"),
    ("MU", "Micron", 3.66, "2026-12-17", 63.6, 366, 795, "EPS", "Memory prices soaring", "Mar est", "2027-03-18"),
    ("AMD", "AMD", 3.64, "2026-11-03", 13.4, 45, 75, "Adjusted operating profit", "Data center up 97%", "Early Feb est", "2027-02-02"),
    ("META", "Meta", 3.60, "2026-10-21", 64.6, 26, -37, "Operating profit", "Hit by a $9.9 billion legal charge", "Jan 27 est", "2027-01-27"),
    ("TSLA", "Tesla", 3.49, "2026-10-21", 28.0, 0, -56, "Operating profit", "Flat sales, heavy AI spending", "Late Jan est", "2027-01-27"),
]


def summary(today: str):
    rows = [dict(zip(_K, r)) for r in _R]
    w = sum(r["weight"] for r in rows)
    up, prof = sum(r["weight"] for r in rows if r["growth"] > 0), sum(r["weight"] for r in rows if r["profit"] > 0)
    share = prof / w
    old = sum(r["next_order"] < today for r in rows)                      # a newer report should be out by now
    return {"as_of": AS_OF, "weights_as_of": WEIGHTS_AS_OF, "rows": rows, "weight": round(w, 1), "sales_up": sum(r["growth"] > 0 for r in rows),
            "profit_up": sum(r["profit"] > 0 for r in rows), "sales_share": up / w, "profit_share": share,
            "read": "STRONG" if share >= 0.75 else "MIXED" if share >= 0.45 else "WEAK", "out_of_date": old}
