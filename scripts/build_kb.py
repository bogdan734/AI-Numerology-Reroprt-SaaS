"""Segment kb/raw/*.txt into the deterministic interpretation grid.

Output: kb/interpretations.json
    {zone: {arcana(str): {source_key: text}}}

Each source document has its own heading convention, captured below in RULES.
Coverage notes (verified against the source docs):
  - Zones 4/5/6 mathematically never produce arcana 1-2 (min sum = 3),
    so their docs legitimately start at 3.
  - Zone 2 (month: Jan/Feb) and zone 3 (year number 1/2) DO need arcana 1-2,
    but the client docs start at 3 -> flagged to client.
  - Two scanned PDFs (Портрет_Личности, Блок_финансов) have no text layer,
    pending OCR.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

KB = Path(__file__).resolve().parent.parent / "kb"
RAW = KB / "raw"
OUT = KB / "interpretations.json"

CARD_NAMES_Z1 = [
    "МАГ", "ЖРИЦА", "ИМПЕРАТРИЦА", "ИМПЕРАТОР", "ИЕРОФАНТ", "ВЛЮБЛЕННЫЕ",
    "КОЛЕСНИЦА", "СПРАВЕДЛИВОСТЬ", "ОТШЕЛЬНИК", "КОЛЕСО ФОРТУНЫ", "СИЛА",
    "ПОВЕШЕННЫЙ", "СМЕРТЬ", "УМЕРЕННОСТЬ", "ДЬЯВОЛ", "БАШНЯ", "ЗВЕЗДА",
    "ЛУНА", "СОЛНЦЕ", "СУД", "МИР", "ШУТ",
]

PAGE_RE = re.compile(r"\[\[page \d+\]\]")

HISTORY_COLUMNS = [
    "Карма, Деяние",
    "Кармические черты характера",
    "Искушение Темными Ангелами",
    "Возврат кармического долга",
    "Точка 0",
    "Болезни тела, сознания, быта",
]


def clean(text: str) -> str:
    text = PAGE_RE.sub("", text)
    lines = [ln.rstrip() for ln in text.splitlines()]
    out: list[str] = []
    for ln in lines:
        s = ln.strip()
        if re.fullmatch(r"\d{1,3}", s):  # bare page numbers
            continue
        out.append(ln)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_by_numbered_headings(text: str, heading_re: str) -> dict[int, str]:
    """Split text at lines matching heading_re (group 1 = arcana number).

    Consecutive sections with the same number are merged (some docs repeat
    the heading, e.g. 'N Аркан — название' then 'N Аркан — это ...').
    """
    pattern = re.compile(heading_re, re.MULTILINE)
    matches = list(pattern.finditer(text))
    sections: dict[int, str] = {}
    for i, m in enumerate(matches):
        n = int(m.group(1))
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        chunk = text[m.start():end].strip()
        sections[n] = (sections[n] + "\n\n" + chunk) if n in sections else chunk
    return sections


def parse_zone1_cards(text: str) -> dict[int, str]:
    """Zone 1 doc uses Tarot card names as headings, in 1..22 order."""
    positions: list[tuple[int, int]] = []  # (char_pos, arcana)
    for idx, name in enumerate(CARD_NAMES_Z1, 1):
        m = re.search(rf"^{name} *$", text, re.MULTILINE)
        if not m:
            raise ValueError(f"Zone-1 doc: card heading not found: {name}")
        positions.append((m.start(), idx))
    positions.sort()
    sections: dict[int, str] = {}
    for i, (start, arcana) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(text)
        sections[arcana] = text[start:end].strip()
    return sections


def parse_history_table(text: str) -> dict[int, str]:
    """Zone 4 'История прошлого воплощения' DOCX table -> labeled text per row."""
    sections: dict[int, str] = {}
    for line in text.splitlines():
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.split("|")]
        if not cells[0].isdigit():
            continue
        n = int(cells[0])
        if not 1 <= n <= 22:
            continue
        body = "\n".join(
            f"{label}: {val}"
            for label, val in zip(HISTORY_COLUMNS, cells[1:])
            if val
        )
        sections[n] = body
    return sections


# (filename, zone, source_key, parser)
RULES = [
    ("core_1__22_Аркана_в_каждой_зоне.txt", "personality", "shadow_matrix_cards",
     parse_zone1_cards),
    ("core_2__Предназначения.txt", "destiny", "destiny_main",
     lambda t: split_by_numbered_headings(t, r"^(\d{1,2}) Аркан\s*$")),
    ("core_3__Материальная_Карма_финансы.txt", "finance", "material_karma",
     lambda t: split_by_numbered_headings(t, r"^(\d{1,2}) аркан:")),
    ("core_4__Карм_Хвост_Нижний_ключ_Главная_проработка.txt", "karma", "karmic_tail",
     lambda t: split_by_numbered_headings(t, r"^(\d{1,2}) Аркан\b")),
    ("core_4__Рекомендации_к_исцелению_по_Арканам.txt", "karma", "healing_recommendations",
     lambda t: split_by_numbered_headings(t, r"^\((\d{1,2})\)")),
    ("core_4__История_прошлого_воплощения_Таблица.txt", "karma", "past_incarnation",
     parse_history_table),
    ("core_5__Зона_комфрта_Точка_входа.txt", "career", "comfort_zone_entry",
     lambda t: split_by_numbered_headings(t, r"^(\d{1,2}) [А-ЯЁ]{2,}")),
    ("core_6__Где_найти_партнера.txt", "relationships", "where_to_find_partner",
     lambda t: split_by_numbered_headings(t, r"^(\d{1,2}) энергия\b")),
    ("core_6__Партнер_по_центру.txt", "relationships", "partner_profile",
     lambda t: split_by_numbered_headings(t, r"^(\d{1,2}) —")),
    ("core_7__Работа_с_картой_здоровья.txt", "health", "health_map",
     lambda t: split_by_numbered_headings(t, r"^\s*(\d{1,2}) энергия\b")),
]


def main() -> None:
    grid: dict[str, dict[str, dict[str, str]]] = {}
    report: list[str] = []
    for filename, zone, source_key, parser in RULES:
        path = RAW / filename
        text = clean(path.read_text(encoding="utf-8"))
        sections = parser(text)
        zone_map = grid.setdefault(zone, {})
        for arcana, body in sorted(sections.items()):
            zone_map.setdefault(str(arcana), {})[source_key] = body.strip()
        nums = sorted(sections)
        report.append(
            f"{zone:<14} {source_key:<26} arcana {nums[0]}-{nums[-1]} "
            f"({len(nums)} blocks, {sum(len(b) for b in sections.values())} chars)"
        )
    OUT.write_text(json.dumps(grid, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(report))
    total = sum(len(srcs) for zone in grid.values() for srcs in zone.values())
    print(f"\nTotal interpretation blocks: {total} -> {OUT}")


if __name__ == "__main__":
    main()
