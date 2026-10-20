import re
from datetime import datetime, timezone

import pytest

from app.ics import build_ics, build_uid, escape_text, fold_line

pytestmark = pytest.mark.unit

NOW = datetime(2026, 10, 15, 12, 0, tzinfo=timezone.utc)


def unfold(text: str) -> str:
    return text.replace("\r\n ", "")


def test_structure_and_crlf(event_config):
    ics = build_ics(event_config, now=NOW)
    assert ics.startswith("BEGIN:VCALENDAR\r\n")
    assert ics.endswith("END:VCALENDAR\r\n")
    assert "\n" not in ics.replace("\r\n", "")  # sin LF sueltos
    for token in (
        "VERSION:2.0",
        "PRODID:",
        "BEGIN:VTIMEZONE",
        "TZID:Europe/Madrid",
        "BEGIN:VEVENT",
        "END:VEVENT",
        "DTSTAMP:20261015T120000Z",
    ):
        assert token in ics


def test_dates_use_event_json(event_config):
    # event.json: 5 y 6 de diciembre, día completo -> DTEND exclusivo el día 7.
    ics = unfold(build_ics(event_config, now=NOW))
    assert "DTSTART;VALUE=DATE:20261205\r\n" in ics
    assert "DTEND;VALUE=DATE:20261207\r\n" in ics
    assert "DTSTART;TZID=" not in ics


def test_single_all_day_event():
    cfg = {"event": {"date": "2026-12-05"}}
    ics = unfold(build_ics(cfg, now=NOW))
    assert "DTSTART;VALUE=DATE:20261205\r\n" in ics
    assert "DTEND;VALUE=DATE:20261206\r\n" in ics


def test_timed_event_when_start_time_given():
    cfg = {"event": {"date": "2026-12-05", "start_time": "10:00", "end_time": "19:00"}}
    ics = unfold(build_ics(cfg, now=NOW))
    assert "DTSTART;TZID=Europe/Madrid:20261205T100000" in ics
    assert "DTEND;TZID=Europe/Madrid:20261205T190000" in ics


def test_uid_is_stable(event_config):
    a = build_ics(event_config, now=NOW)
    b = build_ics(event_config)
    uid_a = re.search(r"UID:(.+)\r\n", a).group(1)
    uid_b = re.search(r"UID:(.+)\r\n", b).group(1)
    assert uid_a == uid_b == build_uid(event_config)
    assert uid_a.endswith("@gesein.example")


def test_lines_are_folded(event_config):
    ics = build_ics(event_config, now=NOW)
    for line in ics.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75


def test_escape_text():
    assert escape_text("a,b;c\\d\ne") == "a\\,b\\;c\\\\d\\ne"
    assert escape_text("x\r\ny\rz") == "x\\ny\\nz"


def test_summary_escaped(event_config):
    cfg = dict(event_config)
    cfg["event"] = dict(event_config["event"], name="Fiesta, BBQ; y más")
    ics = unfold(build_ics(cfg, now=NOW))
    assert "SUMMARY:Fiesta\\, BBQ\\; y más" in ics


def test_placeholders_excluded_from_location(event_config):
    ics = unfold(build_ics(event_config, now=NOW))
    loc = re.search(r"^LOCATION:(.+)\r$", ics, re.M).group(1)
    assert "{{" not in loc
    assert "Toledo" in loc


def test_location_fallback_and_no_geo():
    cfg = {"event": {"date": "2026-12-05"}, "venue": {"name": "{{X}}"}}
    ics = unfold(build_ics(cfg, now=NOW))
    assert "LOCATION:Chalet a las afueras de Madrid" in ics
    assert "GEO:" not in ics


def test_fold_line_multibyte():
    line = "DESCRIPTION:" + "ñ" * 100
    parts = fold_line(line).split("\r\n")
    assert len(parts) > 1
    assert all(len(p.encode("utf-8")) <= 75 for p in parts)
    assert "".join(p[1:] if i else p for i, p in enumerate(parts)) == line
    assert fold_line("corta") == "corta"
