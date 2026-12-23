"""The iPhone app: installable without signing in, everything else behind the password."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api import create_app
from backend.collector import Collector
from backend.config import load_sources
from backend.database import Database
from tests.conftest import NOW

ROOT = Path(__file__).resolve().parents[1]


def app(tmp_path):
    d, src, _ = load_sources({"ACCESS_PASSWORD": "correct-horse", "HOST": "0.0.0.0", "ACCESS_LOCAL_BYPASS": "0", "DB_PATH": str(tmp_path / "a.db")})
    db = Database(src[d].db_path)
    return create_app(src[d], db, Collector(src[d], None, db, lambda: NOW), lambda: NOW)


def test_name_and_icon_load_before_sign_in_and_nothing_else_does(tmp_path):
    c = TestClient(app(tmp_path), client=("127.0.0.1", 5), follow_redirects=False)
    m = c.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["display"] == "standalone" and m.json()["name"] == "Q DATA"
    for i in m.json()["icons"]:
        assert c.get("/" + i["src"]).status_code == 200
    assert "apple-touch-icon" in c.get("/login").text and "apple-touch-icon" in (ROOT / "frontend" / "index.html").read_text()
    for p in ("/", "/app.js", "/icons/app.png"):
        assert c.get(p).status_code == 303
    assert c.get("/api/status").status_code == 401 and c.get("/api/phone").status_code == 401


def test_cookie_is_https_only_behind_https_and_still_works_on_home_wifi(tmp_path):
    c = TestClient(app(tmp_path), follow_redirects=False)
    on = c.post("/login", data={"password": "correct-horse"}, headers={"x-forwarded-proto": "https"}).headers["set-cookie"].lower()
    assert "secure" in on and "httponly" in on
    assert "secure" not in c.post("/login", data={"password": "correct-horse"}).headers["set-cookie"].lower()


def test_phone_layout_is_for_touch_screens_only():
    css = (ROOT / "frontend" / "style.css").read_text()
    assert "(pointer:coarse)" in css.split("/* 1.45.0")[1].split("{")[0]
    assert "if (!IS_TOUCH) return" in (ROOT / "frontend" / "phone.js").read_text()
