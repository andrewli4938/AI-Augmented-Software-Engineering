from datetime import date

import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


def test_create_and_list_habit():
    r = client.post("/habits", json={"name": "Read 20 minutes"})
    assert r.status_code == 200
    hid = r.json()["id"]
    r2 = client.get("/habits")
    assert r2.status_code == 200
    assert any(h["id"] == hid for h in r2.json())


def test_checkin_flow():
    hid = client.post("/habits", json={"name": "Stretch"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 200
    r2 = client.get(f"/habits/{hid}/checkins")
    assert r2.json() == ["2026-09-22"]


def test_checkin_unknown_habit_404():
    r = client.post("/habits/99999/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 404


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        pytest.param([], 0, id="no-checkins"),
        pytest.param(["2026-03-01"], 1, id="today-only"),
        pytest.param(["2026-02-27", "2026-03-01", "2026-02-28"], 3, id="unordered-across-months"),
        pytest.param(["2026-02-27", "2026-02-28"], 0, id="today-missing"),
        pytest.param(["2026-02-26", "2026-02-28", "2026-03-01"], 2, id="stops-at-gap"),
        pytest.param(["2026-02-28", "2026-03-01", "2026-03-01"], 2, id="duplicates-count-once"),
        pytest.param(["2026-03-01", "2026-03-02"], 1, id="future-ignored"),
    ],
)
def test_streak(monkeypatch, days, expected):
    monkeypatch.setattr(main, "get_today", lambda: date(2026, 3, 1))
    hid = client.post("/habits", json={"name": "Run"}).json()["id"]
    for day in days:
        assert client.post(f"/habits/{hid}/checkin", json={"day": day}).status_code == 200
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    assert r.json() == {"habit_id": hid, "streak": expected}


def test_streak_ignores_other_habits(monkeypatch):
    monkeypatch.setattr(main, "get_today", lambda: date(2026, 3, 1))
    first = client.post("/habits", json={"name": "Run"}).json()["id"]
    second = client.post("/habits", json={"name": "Swim"}).json()["id"]
    client.post(f"/habits/{first}/checkin", json={"day": "2026-03-01"})
    assert client.get(f"/habits/{second}/streak").json()["streak"] == 0


def test_streak_unknown_habit_404():
    r = client.get("/habits/99999/streak")
    assert r.status_code == 404
    assert r.json()["detail"] == "unknown habit"


def test_streak_rejects_id_too_large_for_database():
    assert client.get(f"/habits/{2**63}/streak").status_code == 422
    assert client.get(f"/habits/{2**63 - 1}/streak").status_code == 404
