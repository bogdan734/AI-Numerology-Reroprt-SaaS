"""Render report sections into a premium mobile-presentation PDF.

Flow:  sections (JSON)  ->  HTML (Jinja2 + CSS)  ->  PDF

PDF engine, in order of preference:
  1. WeasyPrint  — pure-Python HTML/CSS engine (needs native pango/cairo libs).
  2. headless Chrome  — `--print-to-pdf`, present on most Macs, no native libs.
The HTML is identical for both, so the design is engine-independent.
"""

from __future__ import annotations

import datetime as dt
import shutil
import subprocess
import tempfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"

# Localized chrome (labels) for the template — body text language comes from the
# generated sections themselves.
T = {
    "ru": {
        "title": "Матрица Судьбы",
        "cover_sub": "Персональный разбор",
        "practice": "Практика",
        "closing": "Эта карта — не приговор, а зеркало. Ты уже несёшь в себе всё, "
                   "о чём здесь сказано. Остальное — твой выбор и твой путь.",
        "signature": "PRIMA ✦ KATYA",
    },
    "en": {
        "title": "Matrix of Destiny",
        "cover_sub": "A Personal Reading",
        "practice": "Practice",
        "closing": "This map is a mirror, not a verdict. Everything written here "
                   "already lives in you. The rest is your choice and your path.",
        "signature": "PRIMA ✦ KATYA",
    },
}

# Force autoescape: the template is "report.html.j2" and select_autoescape
# keys off the ".j2" suffix, so it would NOT escape — every value here is
# untrusted (LLM output, buyer-supplied data), so escape unconditionally.
_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES)),
    autoescape=True,
)


def render_html(sections: list[dict], *, reader: str, lang: str = "ru") -> str:
    css = (TEMPLATES / "report.css").read_text(encoding="utf-8")
    template = _env.get_template("report.html.j2")
    return template.render(
        sections=sections, reader=reader, lang=lang,
        t=T.get(lang, T["en"]), css=css,
    )


def _render_with_weasyprint(html: str, out_pdf: Path) -> bool:
    try:
        from weasyprint import HTML
    except Exception:
        return False
    try:
        HTML(string=html, base_url=str(TEMPLATES)).write_pdf(str(out_pdf))
        return True
    except Exception:
        return False


_CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
]


def _find_chrome() -> str | None:
    for c in _CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c
    return None


def _render_with_chrome(html: str, out_pdf: Path) -> bool:
    chrome = _find_chrome()
    if not chrome:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        html_file = Path(tmp) / "report.html"
        html_file.write_text(html, encoding="utf-8")
        # --headless=new is required on modern Chrome; the legacy --headless
        # hangs on a fresh profile. Do NOT pass --user-data-dir: a fresh temp
        # profile triggers first-run setup that hangs in headless print.
        cmd = [
            chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
            "--no-first-run", "--no-default-browser-check",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            html_file.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=90)
        return out_pdf.exists() and proc.returncode == 0


def render_pdf(sections: list[dict], out_pdf: Path, *,
               reader: str, lang: str = "ru") -> str:
    """Render sections to a PDF file. Returns the engine name used."""
    html = render_html(sections, reader=reader, lang=lang)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    if _render_with_weasyprint(html, out_pdf):
        return "weasyprint"
    if _render_with_chrome(html, out_pdf):
        return "chrome"
    raise RuntimeError(
        "No PDF engine available. Install WeasyPrint native deps "
        "(pango/cairo) or a Chromium-based browser."
    )


def reader_label(birth: dt.date, lang: str = "ru") -> str:
    return birth.strftime("%d.%m.%Y")
