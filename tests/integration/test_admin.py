import re

import pytest
from app.admin import resolve_secret_key
from app.config import Settings
from app.main import create_app
from tests.conftest import ADMIN_PASSWORD, ADMIN_USER, EVENT_CONFIG

pytestmark = pytest.mark.integration


def _csrf(client, path="/admin/login"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def _login(client, user=ADMIN_USER, password=ADMIN_PASSWORD):
    return client.post(
        "/admin/login",
        data={"username": user, "password": password, "csrf_token": _csrf(client)},
    )


@pytest.fixture
def people(client, valid_payload):
    client.post("/api/registrations", json=valid_payload)
    client.post(
        "/api/registrations",
        json=dict(
            valid_payload,
            full_name="Grace Hopper",
            email="grace@gesein.example",
            department="sistemas",
            attends_bbq=False,
            attends_paintball=False,
            plus_one=True,
        ),
    )


def test_panel_requires_login(client):
    r = client.get("/admin")
    assert r.status_code == 302
    assert "/admin/login" in r.headers["Location"]
    assert client.get("/admin/export.csv").status_code == 302


def test_wrong_password_is_rejected(client):
    r = _login(client, password="nope")
    assert r.status_code == 401
    assert "incorrectos" in r.get_data(as_text=True)
    assert client.get("/admin").status_code == 302


def test_login_without_csrf_is_400(client):
    r = client.post("/admin/login", data={"username": ADMIN_USER, "password": ADMIN_PASSWORD})
    assert r.status_code == 400


def test_panel_lists_and_filters(client, people):
    assert _login(client).status_code == 302
    r = client.get("/admin")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Ada Lovelace" in html and "Grace Hopper" in html
    assert r.headers["Cache-Control"] == "no-store"

    html = client.get("/admin?q=GRACE").get_data(as_text=True)
    assert "Grace Hopper" in html and "Ada Lovelace" not in html

    html = client.get("/admin?dept=redes").get_data(as_text=True)
    assert "Ada Lovelace" in html and "Grace Hopper" not in html

    html = client.get("/admin?f=plus_one").get_data(as_text=True)
    assert "Grace Hopper" in html and "Ada Lovelace" not in html


def test_like_wildcards_are_literal(client, people):
    _login(client)
    html = client.get("/admin?q=%25").get_data(as_text=True)
    assert "Nadie coincide" in html


def test_export_csv(client, people):
    _login(client)
    r = client.get("/admin/export.csv?dept=sistemas")
    assert r.status_code == 200
    assert r.mimetype == "text/csv"
    text = r.get_data(as_text=True)
    assert text.startswith("﻿id;nombre;email")
    assert "grace@gesein.example" in text and "ada@gesein.example" not in text


def test_csv_neutralises_formulas(client, valid_payload):
    client.post("/api/registrations", json=dict(valid_payload, full_name="=HYPERLINK(1)"))
    _login(client)
    text = client.get("/admin/export.csv").get_data(as_text=True)
    assert "'=HYPERLINK(1)" in text


def test_logout(client):
    _login(client)
    assert client.get("/admin").status_code == 200
    token = _csrf(client, "/admin")
    assert client.post("/admin/logout", data={"csrf_token": token}).status_code == 302
    assert client.get("/admin").status_code == 302


def test_open_redirect_is_ignored(client):
    token = _csrf(client)
    r = client.post(
        "/admin/login?next=https://evil.example",
        data={"username": ADMIN_USER, "password": ADMIN_PASSWORD, "csrf_token": token},
    )
    assert r.headers["Location"].endswith("/admin/")


def test_panel_disabled_without_credentials(tmp_path):
    s = Settings(data_dir=tmp_path, event_config=EVENT_CONFIG, static_dir=tmp_path / "none")
    with create_app(s).test_client() as c:
        assert c.get("/admin").status_code == 404
        assert c.get("/admin/login").status_code == 404


def test_secret_key_is_persisted(tmp_path):
    s = Settings(data_dir=tmp_path)
    key = resolve_secret_key(s)
    assert len(key) == 64
    assert resolve_secret_key(s) == key


def test_toggle_paid_flow(client, people):
    _login(client)
    token = _csrf(client, "/admin")
    r = client.post("/admin/registrations/1/paid", data={"paid": "1", "csrf_token": token})
    assert r.status_code == 302
    html = client.get("/admin?f=paid").get_data(as_text=True)
    assert "Ada Lovelace" in html and "Grace Hopper" not in html
    assert "1/2" in html
    html = client.get("/admin?f=unpaid").get_data(as_text=True)
    assert "Grace Hopper" in html and "Ada Lovelace" not in html
    csv_text = client.get("/admin/export.csv?f=paid").get_data(as_text=True)
    assert ";pagado;" in csv_text and "ada@gesein.example" in csv_text
    assert "grace@gesein.example" not in csv_text


def test_toggle_paid_requires_login_csrf_and_existing_id(client, people):
    assert client.post("/admin/registrations/1/paid", data={"paid": "1"}).status_code == 302
    _login(client)
    assert client.post("/admin/registrations/1/paid", data={"paid": "1"}).status_code == 400
    token = _csrf(client, "/admin")
    r = client.post("/admin/registrations/999/paid", data={"paid": "1", "csrf_token": token})
    assert r.status_code == 404
    r = client.post(
        "/admin/registrations/1/paid",
        data={"paid": "1", "csrf_token": token, "next": "https://evil.example"},
    )
    assert r.headers["Location"].endswith("/admin/")
