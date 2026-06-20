"""End-to-end report pipeline: the autopilot from the brief.

    birth date (+ email)
        -> calculate matrix
        -> generate AI sections (style + language)
        -> render premium mobile PDF
        -> email the PDF to the buyer

This is the single function the landing/payment webhook calls after a paid
order (see app.py).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

from .calc import calculate
from .email_send import send_report
from .generate import DEFAULT_LANG, DEFAULT_STYLE, generate_report
from .pdf import reader_label, render_pdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


@dataclass
class Order:
    birth_date: dt.date
    email: str
    name: str | None = None
    gender: str | None = None      # "male" | "female" | "x"
    style: str = DEFAULT_STYLE
    lang: str = DEFAULT_LANG


@dataclass
class Result:
    order: Order
    pdf_path: Path
    engine: str
    email_status: dict
    sections: int
    steps: list[str] = field(default_factory=list)


def run_order(order: Order, *, send: bool = True, use_cache: bool = True) -> Result:
    steps: list[str] = []

    matrix = calculate(order.birth_date)
    steps.append(f"calc: 7 arcana computed ({order.birth_date.isoformat()})")

    sections = generate_report(matrix, style=order.style, lang=order.lang,
                               name=order.name, gender=order.gender,
                               use_cache=use_cache)
    steps.append(f"generate: {len(sections)} sections "
                 f"(style={order.style}, lang={order.lang})")

    reader = reader_label(order.birth_date, order.lang)
    pdf_path = OUT / (f"report_{order.birth_date.isoformat()}_"
                      f"{order.style}_{order.lang}.pdf")
    engine = render_pdf([s.to_dict() for s in sections], pdf_path,
                        reader=reader, lang=order.lang)
    steps.append(f"pdf: rendered via {engine} -> {pdf_path.name} "
                 f"({pdf_path.stat().st_size} bytes)")

    email_status = {"sent": False, "skipped": True}
    if send:
        email_status = send_report(order.email, pdf_path, lang=order.lang)
        steps.append("email: " + ("dry-run (SMTP not set)" if email_status.get("dry_run")
                                   else f"sent to {order.email}" if email_status.get("sent")
                                   else "skipped"))

    return Result(order=order, pdf_path=pdf_path, engine=engine,
                  email_status=email_status, sections=len(sections), steps=steps)
