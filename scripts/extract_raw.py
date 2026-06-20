"""Extract raw text from every KB document in ~/Desktop/ПРОЕКТ 1 into kb/raw/.

One .txt per source document, named <zone_number>__<slug>.txt, with page
markers ([[page N]]) preserved for PDFs so segmentation can reference pages.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

from docx import Document
from pypdf import PdfReader

KB_SRC = Path.home() / "Desktop" / "ПРОЕКТ 1"
RAW_OUT = Path(__file__).resolve().parent.parent / "kb" / "raw"

SKIP_PATTERNS = ("formula",)  # formula PDFs are already implemented in code
BOOKS = (  # large books -> reserved for optional RAG enrichment, not core grid
    "22_energii_sudby",
    "Коровина",
    "Личный бренд",
)


def slugify(name: str) -> str:
    name = unicodedata.normalize("NFC", name)
    name = re.sub(r"[^\w]+", "_", name, flags=re.UNICODE)
    return name.strip("_")


def extract_pdf(path: Path) -> str:
    reader = PdfReader(path)
    parts = []
    for i, page in enumerate(reader.pages, 1):
        parts.append(f"[[page {i}]]\n{page.extract_text() or ''}")
    return "\n".join(parts)


def extract_docx(path: Path) -> str:
    doc = Document(path)
    parts = []
    for para in doc.paragraphs:
        style = (para.style.name or "").lower() if para.style else ""
        text = para.text.strip()
        if not text:
            continue
        if "heading" in style:
            parts.append(f"\n## {text}")
        else:
            parts.append(text)
    for table in doc.tables:
        parts.append("\n[[table]]")
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            parts.append(" | ".join(cells))
    return "\n".join(parts)


def main() -> None:
    RAW_OUT.mkdir(parents=True, exist_ok=True)
    for src in sorted(KB_SRC.rglob("*")):
        if src.suffix.lower() not in (".pdf", ".docx"):
            continue
        if any(p in src.name.lower() for p in SKIP_PATTERNS):
            continue
        zone_no = src.parent.name.strip()[0]
        book = any(b in src.name for b in BOOKS)
        prefix = "book" if book else "core"
        out = RAW_OUT / f"{prefix}_{zone_no}__{slugify(src.stem)}.txt"
        try:
            text = extract_pdf(src) if src.suffix.lower() == ".pdf" else extract_docx(src)
        except Exception as e:  # noqa: BLE001 — report and continue with the rest
            print(f"FAIL {src.name}: {e}", file=sys.stderr)
            continue
        out.write_text(text, encoding="utf-8")
        print(f"{len(text):>9} chars -> {out.name}")


if __name__ == "__main__":
    main()
