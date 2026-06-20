"""Generate ALL подача variants for one section, side by side.

This is what the client reviews to pick the final voice. Defaults to the
Personality section of the running example date (26.05.1988 -> Arcana 8).

Usage:
    python3 scripts/style_showcase.py [DD.MM.YYYY] [--zone personality]
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcana.calc import Zone, calculate
from arcana.generate import SHORTLIST, STYLES, generate_section
from arcana.kb import gather

OUT = Path(__file__).resolve().parent.parent / "out"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?", default="26.05.1988")
    ap.add_argument("--zone", default="personality",
                    choices=[z.value for z in Zone])
    ap.add_argument("--all", action="store_true",
                    help="show all 5 styles instead of the client shortlist")
    args = ap.parse_args()
    keys = list(STYLES) if args.all else SHORTLIST

    d, m, y = (int(x) for x in args.date.split("."))
    birth = dt.date(y, m, d)
    zone = Zone(args.zone)
    info = gather(calculate(birth))[zone]
    arcana, sources = info["arcana"], info["sources"]

    lines = [
        f"# Подача showcase — {info['title_ru']}, Arcana {arcana}",
        f"*Reader: {birth.strftime('%d.%m.%Y')} — same content, {len(keys)} voices*",
        "",
    ]
    for key in keys:
        s = generate_section(zone, arcana, sources, style=key)
        lines += [
            f"\n---\n",
            f"## {STYLES[key]['label']}",
            f"*{STYLES[key]['blurb']}*\n",
            f"**{s.headline}**\n",
            f"*{s.lede}*\n",
            *[f"{p}\n" for p in s.body],
            f"> {s.pull_quote}\n",
            f"**Try this:** {s.practice}",
        ]

    OUT.mkdir(exist_ok=True)
    path = OUT / f"showcase_{zone.value}_{birth.isoformat()}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    mock = generate_section(zone, arcana, sources, style=keys[0]).mock
    tag = "  [MOCK]" if mock else ""
    print(f"{len(keys)} style variants for {zone.value}/{arcana}{tag}\n-> {path}")


if __name__ == "__main__":
    main()
