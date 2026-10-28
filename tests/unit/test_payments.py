import sqlite3

import pytest
from app import repository
from app.db import connection, init_db
from app.schemas import RegistrationIn

pytestmark = pytest.mark.unit


def _reg(email="ada@gesein.example", name="Ada Lovelace"):
    return RegistrationIn(full_name=name, email=email, department="redes", tshirt_size="M")


def test_registration_creates_unpaid_payment_row(conn):
    created = repository.create_registration(conn, _reg())
    row = conn.execute("SELECT * FROM payments").fetchone()
    assert row["registration_id"] == created["id"]
    assert (row["full_name"], row["email"], row["paid"]) == (
        "Ada Lovelace",
        "ada@gesein.example",
        0,
    )


def test_foreign_key_rejects_orphan_payment(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO payments (registration_id, full_name, email) VALUES (999, 'X', 'x@x.es')"
        )


def test_one_payment_per_registration(conn):
    created = repository.create_registration(conn, _reg())
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO payments (registration_id, full_name, email) VALUES (?, 'X', 'x@x.es')",
            (created["id"],),
        )


def test_paid_only_accepts_0_or_1(conn):
    created = repository.create_registration(conn, _reg())
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE payments SET paid = 2 WHERE registration_id = ?", (created["id"],))


def test_deleting_registration_cascades_to_payment(conn):
    created = repository.create_registration(conn, _reg())
    assert repository.delete_registration(conn, created["id"])
    assert conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0] == 0


def test_set_paid_and_count(conn):
    created = repository.create_registration(conn, _reg())
    assert repository.set_paid(conn, created["id"], True)
    assert repository.count_paid(conn) == 1
    assert repository.search_registrations(conn)[0]["paid"] is True
    assert repository.search_registrations(conn, flags=("unpaid",)) == []
    assert repository.set_paid(conn, created["id"], False)
    assert repository.count_paid(conn) == 0
    assert not repository.set_paid(conn, 999, True)


def test_init_db_backfills_existing_registrations(tmp_path):
    path = tmp_path / "old.db"
    init_db(path)
    with connection(path) as c:
        c.execute("DROP TABLE payments")
        c.execute(
            "INSERT INTO registrations (full_name, email, department, tshirt_size, created_at) "
            "VALUES ('Vieja', 'vieja@x.es', 'tic', 'M', '2026-01-01T00:00:00+00:00')"
        )
        c.commit()
    init_db(path)
    init_db(path)  # idempotente
    with connection(path) as c:
        rows = c.execute("SELECT full_name, paid FROM payments").fetchall()
    assert [(r["full_name"], r["paid"]) for r in rows] == [("Vieja", 0)]
