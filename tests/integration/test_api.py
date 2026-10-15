from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.conftest import ADMIN_TOKEN, EVENT_CONFIG

pytestmark = pytest.mark.integration


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_event(client, event_config):
    r = client.get("/api/event")
    assert r.status_code == 200
    assert r.json() == event_config
    assert r.json()["event"]["date"] == "2026-12-05"


def test_event_config_missing_returns_503(tmp_path):
    s = Settings(
        data_dir=tmp_path, event_config=tmp_path / "nope.json", static_dir=tmp_path / "none"
    )
    with TestClient(create_app(s)) as c:
        assert c.get("/api/event").status_code == 503


def test_create_registration(client, valid_payload):
    r = client.post("/api/registrations", json=valid_payload)
    assert r.status_code == 201, r.text
    body = r.json()
    for key, value in valid_payload.items():
        assert body[key] == value
    assert isinstance(body["id"], int)
    assert "T" in body["created_at"]
    assert "Ada" in body["welcome_message"]


def test_duplicate_is_409_case_insensitive(client, valid_payload):
    assert client.post("/api/registrations", json=valid_payload).status_code == 201
    dup = dict(valid_payload, email="ADA@Gesein.Example", full_name="Otra Ada")
    r = client.post("/api/registrations", json=dup)
    assert r.status_code == 409
    assert "registrado" in r.json()["detail"]


def test_race_duplicate_from_repository_is_409(client, valid_payload, monkeypatch):
    from app import repository

    monkeypatch.setattr(repository, "email_exists", lambda conn, email: False)
    assert client.post("/api/registrations", json=valid_payload).status_code == 201
    assert client.post("/api/registrations", json=valid_payload).status_code == 409


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "malo"},
        {"full_name": "A"},
        {"department": "marketing"},
        {"tshirt_size": "XXXL"},
        {"dietary": "x" * 201},
    ],
)
def test_validation_422(client, valid_payload, changes):
    r = client.post("/api/registrations", json=dict(valid_payload, **changes))
    assert r.status_code == 422


def test_unknown_department_error_location(client, valid_payload):
    r = client.post("/api/registrations", json=dict(valid_payload, department="rrhh"))
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "department"]


def test_stats(client, valid_payload, event_config):
    client.post("/api/registrations", json=valid_payload)
    client.post(
        "/api/registrations",
        json=dict(
            valid_payload,
            email="b@gesein.example",
            department="sistemas",
            attends_bbq=False,
            plus_one=True,
        ),
    )
    r = client.get("/api/stats")
    assert r.status_code == 200
    s = r.json()
    assert s["total"] == 2
    assert s["by_department"]["redes"] == 1
    assert s["by_department"]["sistemas"] == 1
    assert set(s["by_department"]) == {d["id"] for d in event_config["departments"]}
    assert s["paintball"] == 2
    assert s["bbq"] == 1
    assert s["plus_ones"] == 1
    assert "gesein.example" not in r.text


def test_calendar_ics(client):
    r = client.get("/api/calendar.ics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/calendar")
    assert "attachment" in r.headers["content-disposition"]
    assert r.text.startswith("BEGIN:VCALENDAR\r\n")
    assert "DTSTART;TZID=Europe/Madrid:20261205T" in r.text


def test_admin_requires_token(client, valid_payload):
    client.post("/api/registrations", json=valid_payload)
    assert client.get("/api/registrations").status_code == 403
    assert client.get("/api/registrations", headers={"X-Admin-Token": "mal"}).status_code == 403
    r = client.get("/api/registrations", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["email"] == valid_payload["email"]
    assert data[0]["welcome_message"]


def test_admin_disabled_without_env_token(tmp_path):
    s = Settings(
        data_dir=tmp_path, event_config=EVENT_CONFIG, admin_token=None, static_dir=tmp_path / "x"
    )
    with TestClient(create_app(s)) as c:
        assert c.get("/api/registrations", headers={"X-Admin-Token": ""}).status_code == 403
        assert c.get("/api/registrations", headers={"X-Admin-Token": "x"}).status_code == 403


def test_unknown_api_route_is_404(client):
    assert client.get("/api/no-existe").status_code == 404


def test_root_serves_index_html(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<!doctype html><title>GESEIN</title>", encoding="utf-8")
    s = Settings(data_dir=tmp_path / "d", event_config=EVENT_CONFIG, static_dir=static)
    with TestClient(create_app(s)) as c:
        r = c.get("/")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/html")
        assert "GESEIN" in r.text
        # /api sigue funcionando con el estático montado en /
        assert c.get("/api/health").json() == {"status": "ok"}
        assert c.get("/api/no-existe").status_code == 404


def test_real_static_index_if_present():
    index = Path(__file__).resolve().parents[2] / "app" / "static" / "index.html"
    if not index.exists():
        pytest.skip("app/static/index.html aún no existe")
    from app.main import app

    with TestClient(app) as c:
        r = c.get("/")
        assert r.status_code == 200
        assert "text/html" in r.headers["content-type"]


def test_no_static_dir_does_not_fail(client):
    assert client.get("/").status_code == 404
