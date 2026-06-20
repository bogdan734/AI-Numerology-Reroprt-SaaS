"""Interpretation knowledge-base lookup: (zone, arcana) -> source texts."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .calc import Matrix, Zone

KB_PATH = Path(__file__).resolve().parent.parent / "kb" / "interpretations.json"

ZONE_TITLES_RU = {
    Zone.PERSONALITY: "Личность — кто ты",
    Zone.DESTINY: "Предназначение",
    Zone.FINANCE: "Финансы — денежный код",
    Zone.KARMA: "Карма",
    Zone.CAREER: "Карьера и таланты",
    Zone.RELATIONSHIPS: "Отношения и партнёрство",
    Zone.HEALTH: "Здоровье",
}


@lru_cache(maxsize=1)
def load_grid() -> dict:
    return json.loads(KB_PATH.read_text(encoding="utf-8"))


def lookup(zone: Zone, arcana: int) -> dict[str, str]:
    """All source blocks for one (zone, arcana) cell; {} if not digitized."""
    return load_grid().get(zone.value, {}).get(str(arcana), {})


def gather(matrix: Matrix) -> dict[Zone, dict]:
    """Everything needed to build one report: per zone, the arcana and texts."""
    result: dict[Zone, dict] = {}
    for zone, arcana in matrix.zone_arcana().items():
        result[zone] = {
            "arcana": arcana,
            "title_ru": ZONE_TITLES_RU[zone],
            "sources": lookup(zone, arcana),
        }
    return result


def coverage_gaps(matrix: Matrix) -> list[Zone]:
    """Zones whose computed arcana has no interpretation material."""
    return [z for z, d in gather(matrix).items() if not d["sources"]]
