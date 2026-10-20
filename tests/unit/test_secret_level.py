"""Coherencia del nivel secreto (easter egg 8-bit) de ``config/event.json``."""

import pytest

from app.config import load_event_config
from tests.conftest import EVENT_CONFIG

pytestmark = pytest.mark.unit

SPRITES = {"tree", "gift", "target", "flame", "dice", "star", "trophy", "note", "coffee", "heart"}


def _secret() -> tuple[dict, dict]:
    event = load_event_config(EVENT_CONFIG)
    return event, event["secret_level"]


def test_missions_are_complete():
    _, secret = _secret()
    assert secret["missions"], "el nivel secreto necesita al menos una misión"
    for m in secret["missions"]:
        assert m["title"].strip() and m["description"].strip() and m["time"].strip()
        assert m["sprite"] in SPRITES
        assert isinstance(m["xp"], int) and m["xp"] > 0


def test_quests_match_agenda_ids():
    event, secret = _secret()
    agenda_ids = {item["id"] for item in event["agenda"]}
    # Cada misión del roadmap apunta a un punto real de la agenda y no falta ninguno.
    assert set(secret["quests"]) == agenda_ids
    for quest in secret["quests"].values():
        assert quest["title"].strip() and quest["description"].strip()
        assert isinstance(quest["xp"], int) and quest["xp"] > 0
