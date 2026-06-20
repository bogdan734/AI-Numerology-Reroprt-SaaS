"""Assemble the first working report draft (RU source material) for a date.

This is the Day-1/2 deliverable: proof that the deterministic chain
date -> formulas -> (zone, arcana) -> interpretation texts works end to end.
AI rewriting (EN, живой текст) is the Day-3 stage on top of this output.

Usage: python3 scripts/first_report.py [DD.MM.YYYY]
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcana.calc import calculate
from arcana.kb import coverage_gaps, gather

OUT_DIR = Path(__file__).resolve().parent.parent / "out"


def build(date_str: str) -> Path:
    d, m, y = (int(x) for x in date_str.split("."))
    birth = dt.date(y, m, d)
    matrix = calculate(birth)

    lines = [
        f"# Matrix of Destiny — рабочий черновик отчёта",
        f"Дата рождения: **{birth.strftime('%d.%m.%Y')}**",
        "",
        "| Зона | Аркан |",
        "|---|---|",
    ]
    data = gather(matrix)
    for zone, info in data.items():
        lines.append(f"| {info['title_ru']} | {info['arcana']} |")
    lines.append("")

    for zone, info in data.items():
        lines.append(f"\n---\n\n## {info['title_ru']} — Аркан {info['arcana']}\n")
        if not info["sources"]:
            lines.append("⚠️ Для этого аркана в базе пока нет материалов "
                         "(ожидаем от клиента / OCR).")
            continue
        for src_key, text in info["sources"].items():
            lines.append(f"### Источник: {src_key}\n")
            lines.append(text)
            lines.append("")

    gaps = coverage_gaps(matrix)
    if gaps:
        lines.append(f"\n> Зоны без материалов: {', '.join(z.value for z in gaps)}")

    OUT_DIR.mkdir(exist_ok=True)
    out = OUT_DIR / f"report_draft_{birth.isoformat()}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


if __name__ == "__main__":
    date_arg = sys.argv[1] if len(sys.argv) > 1 else "26.05.1988"
    path = build(date_arg)
    print(f"Report draft -> {path} ({path.stat().st_size} bytes)")
