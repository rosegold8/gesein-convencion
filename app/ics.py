"""Generación del evento iCalendar (RFC 5545) para "Añadir a calendario"."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any

CRLF = "\r\n"
TZID = "Europe/Madrid"

# Definición estándar de Europe/Madrid (CET/CEST) para que TZID sea válido.
VTIMEZONE_MADRID: tuple[str, ...] = (
    "BEGIN:VTIMEZONE",
    "TZID:Europe/Madrid",
    "X-LIC-LOCATION:Europe/Madrid",
    "BEGIN:DAYLIGHT",
    "TZOFFSETFROM:+0100",
    "TZOFFSETTO:+0200",
    "TZNAME:CEST",
    "DTSTART:19700329T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
    "END:DAYLIGHT",
    "BEGIN:STANDARD",
    "TZOFFSETFROM:+0200",
    "TZOFFSETTO:+0100",
    "TZNAME:CET",
    "DTSTART:19701025T030000",
    "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU",
    "END:STANDARD",
    "END:VTIMEZONE",
)


def escape_text(value: str) -> str:
    """Escapa un valor TEXT: barra invertida, ``;``, ``,`` y saltos de línea."""
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def fold_line(line: str, limit: int = 75) -> str:
    """Pliega una línea a ``limit`` octetos (UTF-8) sin partir caracteres."""
    if len(line.encode("utf-8")) <= limit:
        return line
    chunks: list[str] = []
    current = ""
    current_len = 0
    max_len = limit
    for ch in line:
        ch_len = len(ch.encode("utf-8"))
        if current_len + ch_len > max_len:
            chunks.append(current)
            current, current_len = "", 0
            max_len = limit - 1  # las continuaciones empiezan con un espacio
        current += ch
        current_len += ch_len
    chunks.append(current)
    return (CRLF + " ").join(chunks)


def _local_dt(date: str, time: str) -> str:
    """``2026-12-05`` + ``10:00`` -> ``20261205T100000``."""
    dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    return dt.strftime("%Y%m%dT%H%M%S")


def _date_value(date: str, days: int = 0) -> str:
    """``2026-12-06`` (+1) -> ``20261207`` (valor DATE para eventos de día completo)."""
    dt = datetime.strptime(date, "%Y-%m-%d") + timedelta(days=days)
    return dt.strftime("%Y%m%d")


def _is_placeholder(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip() or value.strip().startswith("{{")


def build_uid(event: dict[str, Any]) -> str:
    """UID estable derivado del nombre y la fecha del evento."""
    info = event.get("event", {})
    key = f"{info.get('name', '')}|{info.get('date', '')}"
    digest = hashlib.sha1(key.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]
    return f"gesein-fest-{info.get('date', 'na')}-{digest}@gesein.example"


def build_ics(event: dict[str, Any], now: datetime | None = None) -> str:
    """Construye el VCALENDAR completo (líneas terminadas en CRLF)."""
    info = event.get("event", {})
    venue = event.get("venue", {})
    date = info.get("date", "2026-12-05")
    end_date = info.get("end_date") or date
    start = info.get("start_time")
    end = info.get("end_time") or "19:00"
    stamp = (now or datetime.now(UTC)).astimezone(UTC)

    location_parts = [
        str(v)
        for v in (venue.get("name"), venue.get("address"), venue.get("city"))
        if not _is_placeholder(v)
    ]
    location = ", ".join(location_parts) or "Chalet a las afueras de Madrid"

    description_lines = []
    if info.get("tagline"):
        description_lines.append(info["tagline"])
    for item in event.get("agenda", []):
        description_lines.append(f"{item.get('time', '')} {item.get('title', '')}".strip())
    if info.get("dress_code"):
        description_lines.append(f"Dress code: {info['dress_code']}")
    description = "\n".join(description_lines)

    lines: list[str] = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GESEIN - SEIDOR//GESEIN Fest 2026//ES",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        *VTIMEZONE_MADRID,
        "BEGIN:VEVENT",
        f"UID:{build_uid(event)}",
        f"DTSTAMP:{stamp.strftime('%Y%m%dT%H%M%SZ')}",
        # Sin start_time: evento de día(s) completo(s), DTEND exclusivo (día siguiente al último).
        *(
            (
                f"DTSTART;TZID={TZID}:{_local_dt(date, start)}",
                f"DTEND;TZID={TZID}:{_local_dt(end_date, end)}",
            )
            if start
            else (
                f"DTSTART;VALUE=DATE:{_date_value(date)}",
                f"DTEND;VALUE=DATE:{_date_value(end_date, 1)}",
            )
        ),
        f"SUMMARY:{escape_text(info.get('name', 'GESEIN Fest 2026'))}",
        f"DESCRIPTION:{escape_text(description)}",
        f"LOCATION:{escape_text(location)}",
    ]
    lat, lng = venue.get("lat"), venue.get("lng")
    if isinstance(lat, (int, float)) and isinstance(lng, (int, float)):
        lines.append(f"GEO:{lat};{lng}")
    if info.get("organizer"):
        lines.append(f"X-ORGANIZER-NAME:{escape_text(info['organizer'])}")
    lines += [
        "STATUS:CONFIRMED",
        "TRANSP:OPAQUE",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        "DESCRIPTION:Mañana es el GESEIN Fest 2026",
        "TRIGGER:-P1D",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return CRLF.join(fold_line(line) for line in lines) + CRLF
