"""Generate the AI-written report (one подача style) for a birth date.

Usage:
    python3 scripts/generate_report.py [DD.MM.YYYY] [--style intimate_mentor]

Writes structured JSON (-> Day-4 PDF stage) and a readable Markdown preview.
Without ANTHROPIC_API_KEY it runs in mock mode (clearly labeled placeholders).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcana.calc import calculate
from arcana.generate import (
    DEFAULT_LANG,
    DEFAULT_STYLE,
    LANG_DIRECTIVES,
    STYLES,
    generate_report,
)

OUT = Path(__file__).resolve().parent.parent / "out"


LABELS = {
    "ru": {"title": "Твоя Матрица Судьбы", "reading": "Разбор на",
           "voice": "голос", "arcana": "Аркан", "try": "Попробуй"},
    "en": {"title": "Your Matrix of Destiny", "reading": "Reading for",
           "voice": "voice", "arcana": "Arcana", "try": "Try this"},
}


def to_markdown(birth: dt.date, style: str, lang: str, sections) -> str:
    L = LABELS[lang]
    lines = [
        f"# {L['title']}",
        f"*{L['reading']} {birth.strftime('%d.%m.%Y')} · {L['voice']}: {STYLES[style]['label']}*",
        "",
    ]
    for s in sections:
        lines += [
            f"\n---\n",
            f"<small>{s.eyebrow} · {L['arcana']} {s.arcana}</small>",
            f"\n## {s.headline}\n",
            f"*{s.lede}*\n",
            *[f"{p}\n" for p in s.body],
            f"\n> {s.pull_quote}\n",
            f"**{L['try']}:** {s.practice}",
        ]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?", default="26.05.1988")
    ap.add_argument("--style", default=DEFAULT_STYLE, choices=list(STYLES))
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=list(LANG_DIRECTIVES))
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--fix-slop", action="store_true",
                    help="run the stop-slop revision pass on flagged sections")
    ap.add_argument("--name", default=None, help="reader's name (used sparingly)")
    ap.add_argument("--gender", default=None, choices=["male", "female", "x"])
    args = ap.parse_args()

    d, m, y = (int(x) for x in args.date.split("."))
    birth = dt.date(y, m, d)
    matrix = calculate(birth)
    sections = generate_report(matrix, style=args.style, lang=args.lang,
                               name=args.name, gender=args.gender,
                               use_cache=not args.no_cache, fix_slop=args.fix_slop)

    OUT.mkdir(exist_ok=True)
    stem = f"report_{birth.isoformat()}_{args.style}_{args.lang}"
    (OUT / f"{stem}.json").write_text(
        json.dumps([s.to_dict() for s in sections], ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    md_path = OUT / f"{stem}.md"
    md_path.write_text(to_markdown(birth, args.style, args.lang, sections),
                       encoding="utf-8")

    mock = any(s.mock for s in sections)
    tag = "  [MOCK — set ANTHROPIC_API_KEY for real prose]" if mock else ""
    print(f"{len(sections)} sections, style={args.style}{tag}")
    if not mock:
        from arcana.slop_check import scan_report
        slop = scan_report([s.to_dict() for s in sections])
        print(f"slop: avg {slop['avg_score']}/10, {slop['total_flags']} flags"
              + ("  (run with --fix-slop to clean)" if slop["total_flags"] and not args.fix_slop else ""))
    print(f"-> {md_path}")


if __name__ == "__main__":
    main()
