from pathlib import Path

import pytest

from app.config import Settings
from app.main import create_app
from tests.conftest import ADMIN_TOKEN, EVENT_CONFIG

pytestmark = pytest.mark.integration


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_event(client, event_config):
    r = client.get("/api/event")
    assert r.status_code == 200
    assert r.get_json() == event_config
    assert r.get_json()["event"]["date"] == "2026-12-05"


def test_event_config_missing_returns_503(tmp_path):
    s = Settings(
        data_dir=tmp_path, event_config=tmp_path / "nope.json", static_dir=tmp_path / "none"
    )
    with create_app(s).test_client() as c:
        assert c.get("/api/event").status_code == 503


def test_create_registration(client, valid_payload):
    r = client.post("/api/registrations", json=valid_payload)
    assert r.status_code == 201, r.get_data(as_text=True)
    body = r.get_json()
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
    assert "registrado" in r.get_json()["detail"]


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
    assert r.get_json()["detail"][0]["loc"] == ["body", "department"]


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
            brings_board_game=True,
        ),
    )
    r = client.get("/api/stats")
    assert r.status_code == 200
    s = r.get_json()
    assert s["total"] == 2
    assert s["by_department"]["redes"] == 1
    assert s["by_department"]["sistemas"] == 1
    assert set(s["by_department"]) == {d["id"] for d in event_config["departments"]}
    assert s["paintball"] == 2
    assert s["bbq"] == 1
    assert s["plus_ones"] == 1
    assert s["board_games"] == 1
    assert "gesein.example" not in r.get_data(as_text=True)


def test_calendar_ics(client):
    r = client.get("/api/calendar.ics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/calendar")
    assert "attachment" in r.headers["content-disposition"]
    assert r.get_data(as_text=True).startswith("BEGIN:VCALENDAR\r\n")
    assert "DTSTART;VALUE=DATE:20261205" in r.get_data(as_text=True)


def test_admin_requires_token(client, valid_payload):
    client.post("/api/registrations", json=valid_payload)
    assert client.get("/api/registrations").status_code == 403
    assert client.get("/api/registrations", headers={"X-Admin-Token": "mal"}).status_code == 403
    r = client.get("/api/registrations", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert r.status_code == 200
    data = r.get_json()
    assert len(data) == 1
    assert data[0]["email"] == valid_payload["email"]
    assert data[0]["welcome_message"]


def test_admin_disabled_without_env_token(tmp_path):
    s = Settings(
        data_dir=tmp_path, event_config=EVENT_CONFIG, admin_token=None, static_dir=tmp_path / "x"
    )
    with create_app(s).test_client() as c:
        assert c.get("/api/registrations", headers={"X-Admin-Token": ""}).status_code == 403
        assert c.get("/api/registrations", headers={"X-Admin-Token": "x"}).status_code == 403


def test_unknown_api_route_is_404(client):
    assert client.get("/api/no-existe").status_code == 404


def test_root_serves_index_html(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<!doctype html><title>GESEIN</title>", encoding="utf-8")
    s = Settings(data_dir=tmp_path / "d", event_config=EVENT_CONFIG, static_dir=static)
    with create_app(s).test_client() as c:
        r = c.get("/")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/html")
        assert "GESEIN" in r.get_data(as_text=True)
        # /api sigue funcionando con el estático montado en /
        assert c.get("/api/health").get_json() == {"status": "ok"}
        assert c.get("/api/no-existe").status_code == 404


def test_real_static_index_if_present():
    index = Path(__file__).resolve().parents[2] / "app" / "static" / "index.html"
    if not index.exists():
        pytest.skip("app/static/index.html aún no existe")
    from app.main import app

    with app.test_client() as c:
        r = c.get("/")
        assert r.status_code == 200
        assert "text/html" in r.headers["content-type"]


def test_no_static_dir_does_not_fail(client):
    assert client.get("/").status_code == 404


def test_openapi_json(client):
    r = client.get("/api/openapi.json")
    assert r.status_code == 200
    spec = r.get_json()
    assert spec["openapi"].startswith("3.")
    assert "/api/registrations" in spec["paths"]
    assert "RegistrationIn" in spec["components"]["schemas"]


def test_non_object_body_is_422(client):
    r = client.post("/api/registrations", data="no-json", content_type="application/json")
    assert r.status_code == 422
    assert r.get_json()["detail"][0]["loc"] == ["body"]


def test_validation_detail_has_field_loc(client, valid_payload):
    r = client.post("/api/registrations", json=dict(valid_payload, email="malo"))
    detail = r.get_json()["detail"]
    assert detail[0]["loc"] == ["body", "email"]
    assert detail[0]["msg"] and detail[0]["type"]


def test_api_method_not_allowed_is_json(client):
    assert client.delete("/api/health").get_json() == {"detail": "No encontrado"}
    r = client.open("/api/health", method="TRACE")
    assert r.status_code == 405
    assert r.get_json() == {"detail": "Method Not Allowed"}


def test_static_files_and_subdir_index(tmp_path):
    static = tmp_path / "static"
    (static / "css").mkdir(parents=True)
    (static / "index.html").write_text("<p>root</p>", encoding="utf-8")
    (static / "css" / "styles.css").write_text("body{}", encoding="utf-8")
    (static / "css" / "index.html").write_text("<p>css</p>", encoding="utf-8")
    s = Settings(data_dir=tmp_path / "d", event_config=EVENT_CONFIG, static_dir=static)
    with create_app(s).test_client() as c:
        r = c.get("/css/styles.css")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/css")
        assert "css" in c.get("/css/").get_data(as_text=True)
        assert c.get("/no-existe.js").status_code == 404
