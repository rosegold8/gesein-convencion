import sqlite3

import pytest

from app import repository
from app.config import Settings
from app.db import init_db
from app.schemas import RegistrationIn

pytestmark = pytest.mark.unit


def reg(**kw) -> RegistrationIn:
    data = {
        "full_name": "Linus Torvalds",
        "email": "linus@gesein.example",
        "department": "sistemas",
        "attends_bbq": True,
        "attends_paintball": False,
        "tshirt_size": "L",
        "plus_one": True,
    }
    data.update(kw)
    return RegistrationIn.model_validate(data)


def test_init_db_is_idempotent(tmp_path):
    path = tmp_path / "sub" / "x.db"
    init_db(path)
    init_db(path)
    assert path.exists()


def test_create_and_get(conn):
    created = repository.create_registration(conn, reg(), welcome_message="hola")
    assert created["id"] > 0
    assert created["attends_bbq"] is True
    assert created["attends_paintball"] is False
    assert created["welcome_message"] == "hola"
    assert created["created_at"].endswith("+00:00")
    assert repository.get_registration(conn, created["id"]) == created
    assert repository.get_by_email(conn, "LINUS@gesein.example") == created
    assert repository.get_registration(conn, 999) is None
    assert repository.get_by_email(conn, "nadie@gesein.example") is None


def test_duplicate_email_case_insensitive(conn):
    repository.create_registration(conn, reg())
    with pytest.raises(repository.DuplicateEmailError):
        repository.create_registration(conn, reg(email="Linus@GESEIN.example"))
    assert repository.email_exists(conn, "linus@gesein.example")


def test_db_rejects_uppercase_email_directly(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO registrations (full_name, email, department, tshirt_size, created_at)"
            " VALUES ('X', 'UP@X.COM', 'tic', 'M', 'now')"
        )


def test_non_unique_integrity_error_is_reraised(conn):
    conn.execute(
        "CREATE TRIGGER fail_insert BEFORE INSERT ON registrations "
        "BEGIN SELECT RAISE(ABORT, 'otro error'); END"
    )
    with pytest.raises(sqlite3.IntegrityError):
        repository.create_registration(conn, reg())


def test_list_and_delete(conn):
    a = repository.create_registration(conn, reg(email="a@gesein.example"))
    b = repository.create_registration(conn, reg(email="b@gesein.example"))
    assert [r["id"] for r in repository.list_registrations(conn)] == [a["id"], b["id"]]
    assert repository.delete_registration(conn, a["id"]) is True
    assert repository.delete_registration(conn, a["id"]) is False
    assert len(repository.list_registrations(conn)) == 1


def test_stats(conn):
    empty = repository.get_stats(conn, ["tic", "redes"])
    assert empty == {
        "total": 0,
        "by_department": {"tic": 0, "redes": 0},
        "paintball": 0,
        "bbq": 0,
        "plus_ones": 0,
    }
    repository.create_registration(
        conn, reg(email="1@gesein.example", department="redes", attends_paintball=True)
    )
    repository.create_registration(
        conn, reg(email="2@gesein.example", department="redes", attends_bbq=False, plus_one=False)
    )
    repository.create_registration(conn, reg(email="3@gesein.example", department="tic"))
    stats = repository.get_stats(conn, ["tic", "redes", "otro"])
    assert stats["total"] == 3
    assert stats["by_department"] == {"tic": 1, "redes": 2, "otro": 0}
    assert stats["paintball"] == 1
    assert stats["bbq"] == 2
    assert stats["plus_ones"] == 2
    assert repository.get_stats(conn)["by_department"] == {"redes": 2, "tic": 1}


def test_settings_from_env(tmp_path):
    s = Settings.from_env(
        {"DATA_DIR": str(tmp_path), "ADMIN_TOKEN": "  ", "EVENT_CONFIG": "x.json"}
    )
    assert s.admin_token is None
    assert s.db_path == tmp_path / "gesein.db"
    assert str(s.event_config) == "x.json"
    s2 = Settings.from_env({"ADMIN_TOKEN": "abc"})
    assert s2.admin_token == "abc"
