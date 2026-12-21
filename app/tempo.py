"""Hora atual em UTC sem fuso (o SQLite não guarda fuso horário)."""

from datetime import UTC, datetime


def agora() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)
