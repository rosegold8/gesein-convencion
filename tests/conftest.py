from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Evita que ``app.main`` (que crea ``app`` al importarse) escriba en ./data.
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp(prefix="gesein-test-"))

import pytest  # noqa: E402

from app.config import Settings, load_event_config  # noqa: E402
from app.db import connection, init_db  # noqa: E402
from app.main import create_app  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EVENT_CONFIG = PROJECT_ROOT / "config" / "event.json"
ADMIN_TOKEN = "test-admin-token"
ADMIN_USER = "admin"
ADMIN_PASSWORD = "test-password"


@pytest.fixture
def event_config() -> dict:
    return load_event_config(EVENT_CONFIG)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        event_config=EVENT_CONFIG,
        admin_token=ADMIN_TOKEN,
        admin_user=ADMIN_USER,
        admin_password=ADMIN_PASSWORD,
        secret_key="test-secret-key",
        static_dir=tmp_path / "static-missing",
    )


@pytest.fixture
def app(settings: Settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture
def conn(tmp_path: Path):
    db_path = tmp_path / "unit.db"
    init_db(db_path)
    with connection(db_path) as c:
        yield c


@pytest.fixture
def valid_payload() -> dict:
    return {
        "full_name": "Ada Lovelace",
        "email": "ada@gesein.example",
        "department": "redes",
        "attends_bbq": True,
        "attends_paintball": True,
        "dietary": "vegetariana",
        "tshirt_size": "M",
        "plus_one": False,
    }
