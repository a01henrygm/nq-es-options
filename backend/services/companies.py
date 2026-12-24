"""The ten biggest companies in QQQ and their last reports. The numbers come from SEC filings: phone/companies_job.py reads them twice every
weekday on GitHub and publishes companies.json; the apps download that file. Nothing here is typed in."""
from __future__ import annotations
import json

URL = "https://a01henrygm.github.io/nq-es-options/companies.json"


def save(db, text: str) -> bool:
    try:
        j = json.loads(text)
        ok = len(j["rows"]) >= 7 and j["made_at"] and all(isinstance(r["growth"], int) and r["ticker"] for r in j["rows"])
    except (ValueError, KeyError, TypeError):
        return False
    if ok:
        db.set_meta("companies", json.dumps(j))
    return bool(ok)


def summary(db):
    j = json.loads(db.get_meta("companies") or "{}")
    if not j:
        return None
    rows = j["rows"]
    w, known = sum(r["weight"] for r in rows), [r for r in rows if r.get("up") is not None]
    share = sum(r["weight"] for r in known if r["up"]) / (sum(r["weight"] for r in known) or 1)
    return {**j, "weight": round(w, 1), "n": len(rows), "sales_up": sum(r["growth"] > 0 for r in rows), "profit_up": sum(r["up"] for r in known), "profit_n": len(known),
            "profit_share": share, "read": "STRONG" if share >= 0.75 else "MIXED" if share >= 0.45 else "WEAK"}
