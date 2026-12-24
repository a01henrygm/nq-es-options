"""Company reports read from SEC-shaped files. TEST DATA ONLY."""
import json
from datetime import date, datetime, timedelta, timezone

import pytest

from backend.database import Database
from backend.services import companies
from phone import companies_job as cj

NOW = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)


def f(start, end, val, form="10-Q", filed="2026-10-30"):
    return {"start": start, "end": end, "val": val, "form": form, "filed": filed}


def facts(sales, profit):
    q = lambda v: [f("2025-07-01", "2025-09-30", v[0], filed="2025-10-30"), f("2026-01-01", "2026-09-30", 9e12), f("2026-07-01", "2026-09-30", v[1])]
    return {"us-gaap": {"Revenues": {"units": {"USD": q(sales)}}, "OperatingIncomeLoss": {"units": {"USD": q(profit)}}}}


def sub(*times):
    return {"filings": {"recent": {"form": ["8-K"] * len(times) + ["10-Q"], "acceptanceDateTime": [*times, "2026-10-30T10:00:00.000Z"], "items": ["2.02,9.01"] * len(times) + [""]}}}


OLD = ["2026-10-28T20:05:12.000Z", "2026-07-29T20:05:00.000Z", "2026-01-28T21:05:00.000Z"]


def test_quarter_against_the_same_quarter_a_year_before():
    r = cj.company(facts((80e9, 100e9), (30e9, 15e9)), sub(*OLD), NOW.date())
    assert (r["growth"], r["revenue_bn"], r["profit"], r["up"]) == (25, 100.0, -50, False)
    assert r["reported_at"] == "2026-10-28T20:05:12+00:00" and r["next"] == "2027-01-27" and r["newer_at"] is None


def test_fourth_quarter_is_the_year_minus_nine_months():
    x = {"us-gaap": {"S": {"units": {"USD": [f("2025-09-28", "2026-06-27", 300.0), f("2025-09-28", "2026-09-26", 420.0, "10-K")]}}}}
    assert cj.quarters(x, "S") == {date(2026, 9, 26): 120.0}


def test_loss_a_year_ago_has_a_direction_but_no_percent_and_old_companies_are_left_out():
    r = cj.company(facts((80e9, 100e9), (-5e9, 1e9)), sub(*OLD), NOW.date())
    assert r["up"] is True and r["profit"] is None
    assert cj.company(facts((80e9, 100e9), (1e9, 2e9)), sub(*OLD), date(2027, 6, 1)) is None


def test_a_newer_report_is_announced_before_its_numbers():
    r = cj.company(facts((80e9, 100e9), (1e9, 2e9)), sub("2027-01-27T21:05:00.000Z", *OLD), date(2027, 1, 28))
    assert r["newer_at"].startswith("2027-01-27") and r["next"] is None and r["reported_at"].startswith("2026-10-28")


def test_first_numbers_load_until_the_filings_take_over():
    from pathlib import Path
    db = Database(":memory:")
    assert companies.save(db, (Path(__file__).resolve().parents[1] / "phone" / "companies_first.json").read_text())
    s = companies.summary(db)
    assert (s["n"], s["sales_up"], s["profit_up"], s["read"]) == (10, 9, 8, "STRONG")


def test_file_to_app_and_a_bad_run_writes_nothing(tmp_path):
    def get(url, headers=None):
        if "nasdaq" in url:
            raise OSError("blocked")
        if "tickers" in url:
            return {i: {"ticker": s, "cik_str": i + 1} for i, s in enumerate(cj.START)}
        return {"facts": facts((80e9, 100e9), (30e9, 45e9))} if "companyfacts" in url else sub(*OLD)
    p = tmp_path / "c.json"
    cj.build(p, None, get, NOW)
    db = Database(":memory:")
    assert companies.summary(db) is None and companies.save(db, p.read_text())
    s = companies.summary(db)
    assert s["n"] == 10 and s["sales_up"] == s["profit_up"] == 10 and s["read"] == "STRONG" and s["made_at"].startswith("2026-12-24T12")
    assert not companies.save(db, "{}") and not companies.save(db, "<html>") and companies.summary(db)["n"] == 10

    def broken(url, headers=None):
        if "companyfacts" in url:
            raise OSError("down")
        return get(url)
    with pytest.raises(SystemExit):
        cj.build(tmp_path / "x.json", None, broken, NOW)
    assert not (tmp_path / "x.json").exists()
