"""End-to-end run: birth date + email -> PDF -> email (dry-run if no SMTP).

Usage:
    python3 scripts/run_pipeline.py DD.MM.YYYY email@example.com \
        [--style depth_psychologist] [--lang ru] [--no-send]
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcana.generate import DEFAULT_LANG, DEFAULT_STYLE, LANG_DIRECTIVES, STYLES
from arcana.pipeline import Order, run_order


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("date")
    ap.add_argument("email")
    ap.add_argument("--style", default=DEFAULT_STYLE, choices=list(STYLES))
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=list(LANG_DIRECTIVES))
    ap.add_argument("--no-send", action="store_true")
    args = ap.parse_args()

    d, m, y = (int(x) for x in args.date.split("."))
    order = Order(birth_date=dt.date(y, m, d), email=args.email,
                  style=args.style, lang=args.lang)
    result = run_order(order, send=not args.no_send)

    for step in result.steps:
        print(" -", step)
    print(f"\nPDF: {result.pdf_path}")
    print(f"Email: {result.email_status}")


if __name__ == "__main__":
    main()
