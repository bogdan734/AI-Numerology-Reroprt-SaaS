#!/usr/bin/env python3
"""Render a 30-page Personal Blueprint report (megaprompt v3 format) into a
branded mobile PDF **with illustrations / charts** so it never reads as a wall
of text.

Input:  a markdown report split by "### Страница N — TITLE" blocks
        (the calculator/Claude output, or the worked example).
Output: a standalone phone-format HTML (default) — section-cards stacked on a
        soft backdrop, fonts via CDN, fully self-contained for sending. Pass a
        .pdf --out (or --pdf) to also render via headless Chrome.
Theme:  --theme green (PRIMA KATYA) | teal (cream + petrol + gold, numerology).

It detects block types (energy, plus/minus, money open/block, mission timeline,
risk meter, daily protocol, codex, digest, …) and renders a matching graphic.

Usage:
    python3 scripts/render_full_report.py out/example_igor_22111994.md \
        --out out/report_igor_22111994.pdf
"""
from __future__ import annotations
import argparse, base64, html, re, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- official PRIMA KATYA wordmark logos (embedded so the HTML is standalone) --
def _logo_uri(name):
    p = ROOT / "landing" / "img" / "brand" / name
    if not p.exists():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:image/png;base64,{b64}"

LOGO_WHITE = _logo_uri("logo_white.png")   # for dark teal pages (cover)
LOGO_GREEN = _logo_uri("logo_green.png")   # for light cream pages

# ---------------------------------------------------------------- parsing -----
def parse_pages(md: str):
    pages = []
    cur = None
    for line in md.splitlines():
        m = re.match(r"^#{2,3}\s*Страница\s*(\d+)\s*[—-]?\s*(.*)$", line.strip())
        if m:
            if cur: pages.append(cur)
            cur = {"n": int(m.group(1)), "title": m.group(2).strip(), "body": []}
        elif cur is not None:
            if line.strip() == "---":      # block separator inside source
                continue
            cur["body"].append(line.rstrip())
    if cur: pages.append(cur)
    # collapse body into paragraphs (blank-line separated)
    for p in pages:
        paras, buf = [], []
        for ln in p["body"]:
            if ln.strip():
                buf.append(ln.strip())
            elif buf:
                paras.append(" ".join(buf)); buf = []
        if buf: paras.append(" ".join(buf))
        p["paras"] = paras
    return pages

def esc(s: str) -> str:
    return html.escape(s, quote=False)

# ---------------------------------------------------------------- icons -------
# luxury sacred-geometry / symbolic line-art (no hearts, dollars, people, brains, bulbs)
IC = {
 "spiral":'<path d="M12 12.6a1.4 1.4 0 111.4-1.4A3.4 3.4 0 0110 14.6 5.4 5.4 0 014.6 9.2 7.6 7.6 0 0112.2 1.6 9.8 9.8 0 0122 11.4"/>',
 "key":'<circle cx="8.5" cy="8.5" r="4.5"/><path d="M11.7 11.7L20 20M16.5 16.5h3M18 18l2-2"/>',
 "portal":'<path d="M6 21V11a6 6 0 0112 0v10"/><path d="M4 21h16M12 21v-6.5"/>',
 "mountain":'<path d="M3 18.5l6.2-9.5 3.6 5 2.2-3.2 6 7.7z"/><circle cx="17.5" cy="6" r="2"/>',
 "labyrinth":'<rect x="3.5" y="3.5" width="17" height="17" rx="1.2"/><path d="M12 16.5H7.5V7.5h9v9H12v-5h-0.01"/>',
 "sun":'<circle cx="12" cy="12" r="4.4"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5 5l2.1 2.1M16.9 16.9l2.1 2.1M19 5l-2.1 2.1M7.1 16.9l-2.1 2.1"/>',
 "moon":'<path d="M20 13.6A8 8 0 1110.4 4a6.3 6.3 0 009.6 9.6z"/><path d="M16.5 5.5l.5 1.6 1.6.5-1.6.5-.5 1.6-.5-1.6L14.4 7.6l1.6-.5z"/>',
 "path":'<path d="M7 20q5.5-2.5 5.5-8T18 4"/><circle cx="7" cy="20" r="1.5"/><circle cx="18" cy="4" r="1.5"/>',
 "compass":'<circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.6 5.5-5.5 2.6 2.6-5.5z"/><circle cx="12" cy="12" r="1"/>',
 "star":'<path d="M12 2.5v19M2.5 12h19"/><path d="M6.4 6.4l11.2 11.2M17.6 6.4L6.4 17.6"/>',
 "lineage":'<circle cx="12" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="19" r="2"/><path d="M12 7v5M12 12L6 17M12 12l6 5"/>',
 "letter":'<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M3.6 7l8.4 5.6L20.4 7"/>',
 # aliases kept so existing keys resolve to the new symbols
 "energy":'<path d="M12 12.6a1.4 1.4 0 111.4-1.4A3.4 3.4 0 0110 14.6 5.4 5.4 0 014.6 9.2 7.6 7.6 0 0112.2 1.6 9.8 9.8 0 0122 11.4"/>',
 "money":'<circle cx="8.5" cy="8.5" r="4.5"/><path d="M11.7 11.7L20 20M16.5 16.5h3M18 18l2-2"/>',
 "heart":'<path d="M6 21V11a6 6 0 0112 0v10"/><path d="M4 21h16M12 21v-6.5"/>',
 "body":'<path d="M3 18.5l6.2-9.5 3.6 5 2.2-3.2 6 7.7z"/><circle cx="17.5" cy="6" r="2"/>',
 "karma":'<rect x="3.5" y="3.5" width="17" height="17" rx="1.2"/><path d="M12 16.5H7.5V7.5h9v9H12v-5h-0.01"/>',
 "risk":'<circle cx="12" cy="12" r="4.4"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5 5l2.1 2.1M16.9 16.9l2.1 2.1M19 5l-2.1 2.1M7.1 16.9l-2.1 2.1"/>',
 "protocol":'<circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.6 5.5-5.5 2.6 2.6-5.5z"/><circle cx="12" cy="12" r="1"/>',
 "flag":'<path d="M7 20q5.5-2.5 5.5-8T18 4"/><circle cx="7" cy="20" r="1.5"/><circle cx="18" cy="4" r="1.5"/>',
 "mind":'<path d="M20 13.6A8 8 0 1110.4 4a6.3 6.3 0 009.6 9.6z"/><path d="M16.5 5.5l.5 1.6 1.6.5-1.6.5-.5 1.6-.5-1.6L14.4 7.6l1.6-.5z"/>',
 "mission":'<circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.6 5.5-5.5 2.6 2.6-5.5z"/><circle cx="12" cy="12" r="1"/>',
 "codex":'<path d="M12 2.5v19M2.5 12h19"/><path d="M6.4 6.4l11.2 11.2M17.6 6.4L6.4 17.6"/>',
 "profile":'<path d="M12 12.6a1.4 1.4 0 111.4-1.4A3.4 3.4 0 0110 14.6 5.4 5.4 0 014.6 9.2 7.6 7.6 0 0112.2 1.6 9.8 9.8 0 0122 11.4"/>',
}
def icon(name, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">{IC.get(name, IC["star"])}</svg>'

# ------------------------------------------------------------- components -----
def chips(items, kind="plus"):
    return '<div class="chips">' + "".join(
        f'<span class="chip {kind}">{esc(i.strip())}</span>' for i in items if i.strip()) + '</div>'

def split_list(text):
    """'В плюсе: a · b · c' -> (label, [a,b,c])"""
    if ":" in text:
        label, rest = text.split(":", 1)
    else:
        label, rest = "", text
    parts = re.split(r"\s*·\s*|\s*;\s*", rest.strip().rstrip("."))
    return label.strip(), [p for p in parts if p.strip()]

ARC = {  # arcana short archetypes seen in the example
 "22":"Странник","11":"Сила","5":"Жрец","13":"Трансформация",
}

def strength_bar(label, pct, tone="g"):
    return (f'<div class="sb"><span class="sb-l">{esc(label)}</span>'
            f'<span class="sb-t"><span class="sb-f {tone}" style="width:{pct}%"></span></span></div>')

def matrix_diagram(energies):
    """Decorative diamond matrix with the dominant energy numbers at the points."""
    pts = [("50","8"),("92","50"),("50","92"),("8","50")]
    nums = "".join(
        f'<circle cx="{x}" cy="{y}" r="9" fill="#01281A" stroke="#BF9C56"/>'
        f'<text x="{x}" y="{int(y)+3}" text-anchor="middle" font-size="9" fill="#E7D3A6" font-family="Cormorant Garamond,serif">{n}</text>'
        for (x,y),n in zip(pts, energies))
    return ('<div class="matrix"><svg viewBox="-8 -8 116 116">'
            '<rect x="22" y="22" width="56" height="56" transform="rotate(45 50 50)" fill="none" stroke="#BF9C56" stroke-width=".7"/>'
            '<rect x="32" y="32" width="36" height="36" transform="rotate(45 50 50)" fill="none" stroke="#BF9C56" stroke-width=".5" opacity=".5"/>'
            '<line x1="50" y1="8" x2="50" y2="92" stroke="#BF9C56" stroke-width=".4" opacity=".5"/>'
            '<line x1="8" y1="50" x2="92" y2="50" stroke="#BF9C56" stroke-width=".4" opacity=".5"/>'
            f'{nums}'
            '<circle cx="50" cy="50" r="3.2" fill="#BF9C56"/></svg></div>')

def timeline_35():
    return ('<div class="tl"><div class="tl-track">'
            '<div class="tl-seg a"><span>до 34</span><small>борьба с силой</small></div>'
            '<div class="tl-mark">35<small>порог</small></div>'
            '<div class="tl-seg b"><span>после 35</span><small>мировой масштаб</small></div>'
            '</div></div>')

def risk_meter(code):
    return (f'<div class="rm"><div class="rm-head">{icon("risk","ic-g")}<b>{esc(code)}</b>'
            '<span>«Феникс на подъёме»</span></div>'
            '<div class="rm-bar"><span class="rm-fill"></span>'
            '<span class="rm-dot" style="left:78%"></span></div>'
            '<div class="rm-cap"><span>созидание</span><span>срыв на подъёме</span></div></div>')

# ------------------------------------------------------------- page render ----
def render_kicker(p):
    return (f'<div class="kicker"><span class="kdot"></span> Стр. {p["n"]:02d}</div>')

def para_blocks(paras, page_title=""):
    """Render paragraphs, turning recognised lists into graphic blocks."""
    out, plus_buf = [], []
    PREFIX = {
        "в плюсе":("plus","✦ В плюсе"), "в минусе":("minus","— В минусе"),
        "сильные стороны":("plus","✦ Сильные стороны"), "уязвимости":("minus","— Уязвимости"),
        "открывает":("plus","✦ Открывает деньги"), "блокирует":("minus","— Блокирует деньги"),
        "что помогает психике":("plus","✦ Помогает"), "что разрушает психику":("minus","— Разрушает"),
    }
    def flush_pair():
        nonlocal plus_buf
        if plus_buf:
            out.append('<div class="split">' + "".join(plus_buf) + '</div>'); plus_buf=[]
    for para in paras:
        low = para.lower()
        matched = None
        for key,(kind,title) in PREFIX.items():
            if low.startswith(key):
                matched=(kind,title); break
        if matched:
            kind,title = matched
            _, items = split_list(para)
            block = (f'<div class="col {kind}"><div class="col-h">{esc(title)}</div>'
                     + chips(items, kind) + '</div>')
            plus_buf.append(block)
            if kind=="minus":  # pair complete
                flush_pair()
            continue
        flush_pair()
        # "Как выйти..."/"Как усилить..." -> highlighted advice
        if re.match(r"^(как выйти|как усилить|совет|практика|духовное послание)", low):
            lbl, rest = (para.split(":",1)+[""])[:2] if ":" in para else (para, "")
            out.append(f'<div class="advice"><span class="advice-l">{esc(lbl.strip())}</span>{esc(rest.strip())}</div>')
            continue
        # morning / evening / surroundings -> protocol cards
        if re.match(r"^(утро|вечер|окружение)\s*:", low):
            lbl, rest = para.split(":",1)
            out.append(f'<div class="proto"><div class="proto-h">{icon("protocol","ic-g")}{esc(lbl.strip())}</div>'
                       f'<p>{esc(rest.strip())}</p></div>')
            continue
        # codex principle
        mm = re.match(r"^Принцип\s+(\w+)\s*[—-]\s*(.*)$", para)
        if mm:
            out.append(f'<div class="principle"><span class="pr-n">{icon("codex","ic-g")}</span>'
                       f'<div><b>{esc(mm.group(1).capitalize())}.</b> {esc(mm.group(2))}</div></div>')
            continue
        out.append(f'<p>{esc(para)}</p>')
    flush_pair()
    return "".join(out)

def detect(title):
    t = title.lower()
    if "обложк" in t: return "cover"
    if "письмо от кати" in t: return "letter"
    if "одной строке" in t: return "oneliner"
    if "энергетический профиль" in t: return "profile"
    if "мисси" in t and "масштаб" in t: return "mission"
    if "программа риска" in t: return "risk"
    if "родовая программа" in t: return "lineage"
    if "главное из этого" in t: return "digest"
    if "заключительное письмо" in t: return "closing"
    return "text"

ICON_FOR = [   # title keyword -> luxury symbol
 ("любовь","portal"),("отношения","portal"),("здоровье","mountain"),("тело","mountain"),
 ("финанс","key"),("деньги","key"),("карма","labyrinth"),
 ("предназначен","compass"),("профессиональн","mountain"),("профессия","mountain"),
 ("роль в мире","mountain"),("карьер","mountain"),("протокол","sun"),
 ("красные флаги","path"),("психика","moon"),("кодекс","star"),("сводная","compass"),
 ("ресурс","spiral"),("талант","spiral"),("энерг","spiral"),
 ("миссия","compass"),("масштаб","compass"),("родов","lineage"),("прошл","lineage"),
]
def title_icon(title):
    t=title.lower()
    for key,name in ICON_FOR:
        if key in t: return name
    return "star"

def arcana_in_title(title):
    m=re.search(r"\((\d+)\)", title)
    return m.group(1) if m else None

def render_page(p, energies):
    kind = detect(p["title"])
    title = p["title"]
    if kind=="cover":
        epi = next((x for x in p["paras"] if x.startswith("«")), "")
        name = next((x for x in p["paras"] if x not in (epi,"PERSONAL BLUEPRINT","Инструкция к себе") and not x[:4].isdigit() and "PERSONAL" not in x.upper() and len(x)<40), "")
        date = next((x for x in p["paras"] if re.match(r"\d{2}\.\d{2}\.\d{4}", x)), "")
        logo = f'<img class="logo" src="{LOGO_WHITE}" alt="PRIMA KATYA">' if LOGO_WHITE else '<div class="brand">PRIMA KATYA</div>'
        return f'''<section class="page cover">
          <div class="cover-top">{logo}</div>
          <div><div class="sub">PERSONAL BLUEPRINT · ИНСТРУКЦИЯ К СЕБЕ</div>
          <h1>{esc(name)}</h1><div class="reader">{esc(date)}</div>
          <div class="epigraph">{esc(epi)}</div></div>
          {matrix_diagram(energies)}
        </section>'''
    if kind=="oneliner":
        quote = next((x for x in p["paras"] if x.startswith("«")), p["paras"][0] if p["paras"] else "")
        chipline = next((x for x in p["paras"] if "·" in x and not x.startswith("«")), "")
        cs = "".join(f'<span class="chip plus">{esc(c.strip())}</span>' for c in chipline.split("·") if c.strip())
        return f'''<section class="page green feature">
          <div class="symwm">{icon("compass","sw")}</div>
          {render_kicker(p)}<div class="oneliner">{esc(quote)}</div>
          <div class="chips center">{cs}</div></section>'''
    if kind=="profile":
        body = para_blocks(p["paras"], title)
        bars = ("".join(strength_bar(f"{ARC.get(n,'Энергия')} ({n})", pct, "g")
                for n,pct in zip(energies,[90,82,70,76])))
        return f'''<section class="page">{render_kicker(p)}
          <div class="title-row">{icon("compass","ic-g")}<h2 class="title">{esc(title)}</h2></div>
          {matrix_diagram(energies)}
          <div class="bars">{bars}</div>{body}</section>'''
    if kind=="mission":
        return f'''<section class="page">{render_kicker(p)}<div class="title-row">{icon("mission","ic-g")}<h2 class="title">{esc(title)}</h2></div>
          {timeline_35()}{para_blocks(p["paras"],title)}</section>'''
    if kind=="risk":
        code = re.search(r"\(([\d.]+)\)", title)
        return f'''<section class="page">{render_kicker(p)}<div class="title-row">{icon("risk","ic-g")}<h2 class="title">{esc(title)}</h2></div>
          {risk_meter(code.group(1) if code else "11.9.16")}{para_blocks(p["paras"],title)}</section>'''
    if kind=="digest":
        return render_digest(p)
    if kind in ("letter","closing"):
        body = "".join(f'<p>{esc(x)}</p>' for x in p["paras"])
        sig = '<div class="sig">Обнимаю ♥ &nbsp;PRIMA KATYA</div>' if kind=="closing" else ""
        return f'''<section class="page letterpage">{render_kicker(p)}<div class="title-row">{icon("letter","ic-g")}<h2 class="title">{esc(title)}</h2></div>
          <div class="letterbody">{body}</div>{sig}</section>'''
    # generic text page; energy pages get a big faded arcana numeral for depth
    arc = arcana_in_title(title)
    wm = f'<div class="wm">{arc}</div>' if arc else ""
    ti = title_icon(title)
    symwm = f'<div class="symwm">{icon(ti,"sw")}</div>'   # huge faded archetypal symbol (premium)
    head = f'<div class="title-row">{icon(ti,"ic-g")}<h2 class="title">{esc(title)}</h2></div>'
    return f'''<section class="page">{render_kicker(p)}{symwm}{wm}{head}{para_blocks(p["paras"],title)}</section>'''

def render_digest(p):
    items = []
    for para in p["body"]:          # raw lines, not collapsed paragraphs
        s = para.strip()
        if not s: continue
        if s.lower().startswith("если перечитывать"):
            items.append(f'<p class="dg-lead">{esc(s)}</p>'); continue
        if s.isupper() and len(s) < 40:
            items.append(f'<div class="dg-h"><span class="kdot gold"></span>{esc(s)}</div>')
        elif s.startswith("@") or "обнимаю" in s.lower():
            items.append(f'<div class="dg-sig">{esc(s)}</div>')
        else:
            if ":" in s and len(s.split(":",1)[0]) < 28:
                k,v = s.split(":",1)
                items.append(f'<div class="dg-i"><b>{esc(k)}:</b>{esc(v)}</div>')
            else:
                items.append(f'<div class="dg-i">{esc(s)}</div>')
    return (f'<section class="page green digest">{render_kicker(p)}'
            f'<h2 class="title light">Главное из этого отчёта</h2>'
            + "".join(items) + '</section>')

# ---------------------------------------------------------------- CSS ---------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Manrope:wght@300;400;500;600;700&display=swap');
@page { size: 96mm 188mm; margin: 0; }
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
:root{--green:#01281A;--green-deep:#01160E;--blush:#F4EBE9;--blush2:#EFE3DF;--paper:#FCFAF8;--char:#1B1E1C;--ink:#1B1E1C;--soft:#4A4640;--muted:#8A857C;--line:#E6D6D0;--gold:#BF9C56;--golds:#E7D3A6;--terra:#B0674C;
--serif:"Cormorant Garamond",Georgia,serif;--sans:"LT Superior","Manrope",Arial,sans-serif;
--grain:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='150' height='150'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");}
html,body{margin:0;padding:0;font-family:var(--sans);font-weight:300;color:var(--ink);background:var(--paper)}
/* one section = exactly one sheet: fixed-height sheet, content shrunk to fit, no spill */
.page{position:relative;width:96mm;height:188mm;overflow:hidden;padding:5mm 7mm 3mm;background:var(--paper);display:flex;flex-direction:column;page-break-after:always;break-after:page}
.page:last-child{page-break-after:auto}
/* green brand footer mark on every paper sheet */
.page:not(.cover):not(.green)::after{content:"PRIMA KATYA";margin-top:auto;padding-top:3mm;text-align:center;font-family:var(--serif);font-size:6.4pt;letter-spacing:3px;color:var(--green);opacity:.5}
.split,.matrix,.tl,.rm,.proto,.principle,.advice,.bars,.title-row,.col,.oneliner{break-inside:avoid}
p{break-inside:avoid}
.ic{width:5mm;height:5mm;stroke:var(--gold)}.ic-g{width:5.4mm;height:5.4mm;stroke:var(--gold);flex:0 0 auto}.ic-s{width:3.4mm;height:3.4mm;stroke:var(--gold)}
.kicker{display:flex;align-items:center;gap:1.8mm;font-family:var(--sans);font-weight:600;font-size:6pt;letter-spacing:2.6px;text-transform:uppercase;color:var(--gold);margin:0 0 5mm;opacity:.92}
/* clean editorial header — NO band: serif teal title + short gold flourish rule */
.title-row{position:relative;display:flex;gap:2.8mm;align-items:flex-start;margin:0 0 4.6mm;padding:0 0 3.2mm;background:none;z-index:1}
.title-row::after{content:"";position:absolute;left:0;bottom:0;width:13mm;height:.5mm;background:var(--gold);border-radius:1px}
.title-row .ic-g{stroke:var(--gold);width:5mm;height:5mm;flex:0 0 auto;margin-top:.8mm}
.title-row .title{flex:1;min-width:0;color:var(--green);font-size:16.5pt;line-height:1.06}
.title{font-family:var(--serif);font-weight:600;font-size:16pt;line-height:1.08;color:var(--green);margin:0}
.title.light{color:var(--blush)}
/* big faded arcana numeral behind the header — emotional depth */
.wm{position:absolute;top:1mm;right:-1mm;font-family:var(--serif);font-weight:600;font-size:56pt;line-height:1;color:var(--green);opacity:.07;z-index:0;pointer-events:none}
.symwm{display:none}   /* huge archetypal symbol watermark — shown only in premium */
p{font-size:11pt;line-height:1.62;margin:0 0 2.4mm;color:var(--ink)}
.letterbody p:first-child::first-letter{font-family:var(--serif);font-size:24pt;float:left;line-height:.8;padding:.6mm 1.6mm 0 0;color:var(--gold)}
/* cover */
.cover,.green{page-break-before:always;page-break-after:always;min-height:188mm}
.cover{display:flex;flex-direction:column;height:188mm;overflow:hidden;color:var(--blush);text-align:center;justify-content:space-between;align-items:center;background:radial-gradient(120% 78% at 50% 12%,#0A4A30,#01281A 52%,#01160E)}
.cover::after{content:"";position:absolute;inset:0;background-image:var(--grain);background-size:150px;opacity:.13;mix-blend-mode:overlay;pointer-events:none}
.cover>*{position:relative;z-index:1}
.cover-top{display:flex;flex-direction:column;align-items:center;margin-top:6mm}
.brand{font-family:var(--serif);font-weight:600;font-size:11pt;letter-spacing:3px}.brand .st{color:var(--golds)}
.logo{display:block;width:62mm;height:auto;margin:3mm auto 1mm}
.crest{width:26mm;height:26mm;margin:3mm 0}
/* small gold diamond replacing the decorative stars */
.kdot{display:inline-block;width:1.5mm;height:1.5mm;background:var(--gold);transform:rotate(45deg);border-radius:.3mm;flex:0 0 auto}
.dg-h .kdot{background:var(--golds)}
.cover .sub{font-weight:600;font-size:8pt;letter-spacing:3px;color:var(--golds);text-transform:uppercase}
.cover h1{font-family:var(--serif);font-weight:600;font-size:26pt;margin:3mm 0 1mm}
.cover .reader{font-family:var(--serif);font-style:italic;font-size:13pt;color:var(--golds)}
.epigraph{font-family:var(--serif);font-style:italic;font-size:13pt;line-height:1.4;color:var(--blush);max-width:62mm;margin:6mm auto 0;opacity:.92}
.matrix{display:flex;justify-content:center;margin:2mm 0 1.6mm}.matrix svg{width:30mm;height:30mm}
.cover .matrix svg{width:42mm;height:42mm}
/* green feature / oneliner */
.green{display:flex;flex-direction:column;color:var(--blush);background:radial-gradient(120% 90% at 50% 10%,#0A4A30,#01281A 60%,#01160E)}
.green::after{content:"";position:absolute;inset:0;background-image:var(--grain);background-size:150px;opacity:.12;mix-blend-mode:overlay;pointer-events:none}
.green>*{position:relative;z-index:1}
.feature{justify-content:center;text-align:center}
.oneliner{font-family:var(--serif);font-style:italic;font-weight:500;font-size:15pt;line-height:1.3;color:var(--blush);margin:3mm 0 5mm}
.chips{display:flex;flex-wrap:wrap;gap:1.3mm;margin:1.6mm 0 2.4mm}.chips.center{justify-content:center}
.chip{font-size:8pt;line-height:1.3;padding:1.2mm 2.4mm;border-radius:20px;border:1px solid var(--line);color:var(--soft);background:#fff}
.chip.plus{border-color:rgba(1,40,26,.18);color:var(--green);background:rgba(1,40,26,.05)}
.chip.minus{border-color:rgba(176,103,76,.28);color:var(--terra);background:rgba(176,103,76,.06)}
.green .chip{background:rgba(244,235,233,.06);border-color:rgba(231,211,166,.25);color:var(--golds)}
/* split plus/minus */
.split{display:grid;grid-template-columns:1fr 1fr;gap:2mm;margin:2.2mm 0}
.col{border-radius:2.4mm;padding:2.2mm 2.4mm .6mm;border:1px solid var(--line)}
.col.plus{background:rgba(1,40,26,.04);border-color:rgba(1,40,26,.14)}
.col.minus{background:rgba(176,103,76,.05);border-color:rgba(176,103,76,.2)}
.col-h{font-family:var(--sans);font-weight:600;font-size:6.6pt;letter-spacing:.4px;text-transform:uppercase;margin-bottom:1.8mm}
.col.plus .col-h{color:var(--green)}.col.minus .col-h{color:var(--terra)}
.col .chips{flex-direction:column;gap:1mm}.col .chip{width:100%;border:none;background:none;padding:.6mm 0 .6mm 3.4mm;position:relative;border-radius:0;font-size:8pt;line-height:1.35}
.col.plus .chip::before{content:"✦";position:absolute;left:0;color:var(--gold);font-size:6pt;top:1.6mm}
.col.minus .chip::before{content:"—";position:absolute;left:0;color:var(--terra);top:1mm}
/* advice */
.advice{border-left:2px solid var(--gold);background:linear-gradient(90deg,rgba(191,156,86,.08),transparent);padding:2mm 2.4mm;border-radius:0 2.4mm 2.4mm 0;margin:2mm 0;font-size:9pt;line-height:1.5;color:var(--green)}
.advice-l{display:block;font-family:var(--sans);font-weight:600;font-size:6.2pt;letter-spacing:1.2px;text-transform:uppercase;color:var(--gold);margin-bottom:.6mm}
/* strength bars */
.bars{margin:1.6mm 0 2.2mm;display:flex;flex-direction:column;gap:1.4mm}
.sb{display:flex;align-items:center;gap:2mm}.sb-l{font-size:6.6pt;letter-spacing:.3px;color:var(--soft);width:26mm;flex:0 0 auto}
.sb-t{flex:1;height:2.6mm;border-radius:3mm;background:var(--blush2);overflow:hidden}
.sb-f{display:block;height:100%;border-radius:3mm}.sb-f.g{background:linear-gradient(90deg,var(--green),var(--gold))}
/* timeline */
.tl{margin:3mm 0}.tl-track{display:flex;align-items:stretch;border-radius:3mm;overflow:hidden;border:1px solid var(--line)}
.tl-seg{flex:1;padding:3mm;text-align:center;font-family:var(--sans)}.tl-seg span{display:block;font-weight:600;font-size:9pt;color:var(--green)}
.tl-seg small{font-size:7pt;color:var(--muted)}.tl-seg.a{background:var(--blush2)}.tl-seg.b{background:rgba(1,40,26,.06)}
.tl-mark{display:flex;flex-direction:column;justify-content:center;align-items:center;background:var(--green);color:var(--golds);padding:0 3mm;font-family:var(--serif);font-size:14pt;font-weight:600}
.tl-mark small{font-family:var(--sans);font-size:5.6pt;letter-spacing:1px;text-transform:uppercase;color:rgba(231,211,166,.7)}
/* risk meter */
.rm{margin:3mm 0;border:1px solid rgba(176,103,76,.25);border-radius:3mm;padding:3mm;background:rgba(176,103,76,.04)}
.rm-head{display:flex;align-items:center;gap:2mm;font-size:9pt;color:var(--terra)}.rm-head b{font-family:var(--serif);font-size:12pt}.rm-head span{color:var(--muted);font-size:7.6pt;margin-left:auto;font-style:italic}
.rm-bar{position:relative;height:3mm;border-radius:3mm;margin:3mm 0 1.6mm;background:linear-gradient(90deg,#1f7a4f,#BF9C56,#B0674C)}
.rm-dot{position:absolute;top:-1mm;width:5mm;height:5mm;border-radius:50%;background:#fff;border:2px solid var(--terra);transform:translateX(-50%)}
.rm-cap{display:flex;justify-content:space-between;font-size:7pt;color:var(--muted);text-transform:uppercase;letter-spacing:.6px}
/* protocol / principle */
.proto{border:1px solid var(--line);border-radius:2.4mm;padding:2.2mm 2.4mm;margin:1.8mm 0;background:#fff}
.proto-h{display:flex;align-items:center;gap:1.6mm;font-family:var(--sans);font-weight:600;font-size:7.2pt;letter-spacing:.5px;text-transform:uppercase;color:var(--green);margin-bottom:1mm}
.proto p{font-size:9pt;margin:0}
.principle{display:flex;gap:2mm;align-items:flex-start;padding:1.8mm 0;border-bottom:1px solid var(--line)}
.principle div{font-size:9pt;line-height:1.5}.principle b{color:var(--green)}
/* letter / closing */
.letterpage .letterbody p{font-size:9.6pt;line-height:1.58}
.sig{margin-top:auto;padding-top:3mm;font-family:var(--sans);font-weight:600;font-size:7pt;letter-spacing:2px;text-transform:uppercase;color:var(--gold)}
/* digest */
.digest{gap:0}
.dg-h{display:flex;align-items:center;gap:1.6mm;font-family:var(--sans);font-weight:700;font-size:6.6pt;letter-spacing:1.8px;text-transform:uppercase;color:var(--golds);margin:2.6mm 0 1.2mm}
.dg-i{font-size:8.2pt;line-height:1.42;color:rgba(244,235,233,.82);padding:.8mm 0 .8mm 2.4mm;border-left:1px solid rgba(231,211,166,.3);margin-bottom:.6mm}
.dg-i b{color:var(--blush)}
.dg-sig{font-family:var(--serif);font-style:italic;font-size:10.5pt;color:var(--golds);margin-top:3mm;text-align:center}
.dg-lead{font-family:var(--serif);font-style:italic;font-size:9pt;color:rgba(244,235,233,.7);margin-bottom:1.4mm}
/* closing thank-you slide */
.thanks{justify-content:center;align-items:center;text-align:center}
.thanks .logo{width:52mm;margin:0 auto 9mm}
.thanks .ty-eyebrow{font-family:var(--sans);font-weight:600;font-size:6.4pt;letter-spacing:3px;text-transform:uppercase;color:var(--golds);margin-bottom:4mm}
.thanks .ty-h{font-family:var(--serif);font-weight:600;font-size:23pt;line-height:1.12;color:var(--blush);margin:0 auto 5mm;max-width:70mm}
.thanks .ty-p{font-size:9.6pt;line-height:1.62;color:rgba(244,235,233,.82);max-width:64mm;margin:0 auto 7mm}
.thanks .ty-sig{font-family:var(--serif);font-style:italic;font-size:14pt;color:var(--golds)}
.thanks .symwm{display:block;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:120mm;height:120mm;opacity:.06;color:var(--golds);z-index:0;pointer-events:none}
.thanks .symwm svg{width:100%;height:100%;stroke-width:.6}
"""

# ---- SITE STYLE: match prima_katya_landing_v3 visual system on the report ----
# Eyebrow gold pill, white-card-on-blush content, radial-teal hero/thanks, italic em accent
SITE_CSS = """
.sitestyle .page{background:var(--blush2);padding:8mm 6mm 5mm}
.sitestyle .page.cover,.sitestyle .page.green{background:radial-gradient(120% 80% at 50% 16%,#15616E,#0C4754 55%,#06303A)}
.sitestyle .kicker{display:inline-flex;align-items:center;gap:2mm;background:rgba(193,154,75,.15);border:1px solid rgba(193,154,75,.32);color:var(--gold);font-size:6pt;font-weight:600;letter-spacing:2.2px;text-transform:uppercase;padding:1.4mm 3mm;border-radius:30px;margin:0 0 6mm;opacity:1}
.sitestyle .kdot{background:var(--gold)}
.sitestyle .title-row{padding-bottom:4mm;margin:0 0 5mm}
.sitestyle .title-row::after{height:.45mm;background:var(--gold);width:14mm}
.sitestyle .title{font-size:18pt;line-height:1.06;color:var(--green);font-weight:600}
.sitestyle .title em,.sitestyle .title-row .title em{font-style:italic;color:var(--gold);font-weight:600}
.sitestyle .ic-g{stroke:var(--gold);width:5.6mm;height:5.6mm}
/* white card wrapping the content body — exactly the v3 card aesthetic */
.sitestyle .page>p,.sitestyle .page>.split,.sitestyle .page>.advice,.sitestyle .page>.proto,.sitestyle .page>.principle,.sitestyle .page>.bars,.sitestyle .page>.matrix,.sitestyle .page>.tl,.sitestyle .page>.rm,.sitestyle .page>.chips{position:relative;z-index:2}
.sitestyle .page::before{content:"";position:absolute;left:3mm;right:3mm;top:18mm;bottom:11mm;background:#fff;border:1px solid var(--blush2);border-radius:5mm;box-shadow:0 1mm 6mm rgba(12,71,84,.06);z-index:0;pointer-events:none}
.sitestyle .page.cover::before,.sitestyle .page.green::before{display:none}
.sitestyle .page>*{position:relative;z-index:1}
.sitestyle p{font-size:10pt;line-height:1.62;color:var(--ink)}
.sitestyle .advice{border:1px solid rgba(193,154,75,.35);border-left:3px solid var(--gold);background:linear-gradient(90deg,rgba(193,154,75,.1),rgba(193,154,75,.02));border-radius:0 3mm 3mm 0;padding:3mm 3.4mm;margin:3mm 0}
.sitestyle .advice-l{color:var(--gold);letter-spacing:2px;font-size:6.4pt}
.sitestyle .proto{background:#fff;border:1px solid var(--blush2);border-radius:3mm;box-shadow:0 .6mm 2mm rgba(12,71,84,.05)}
.sitestyle .col{background:#fff;border-radius:3mm;border:1px solid var(--blush2);box-shadow:0 .6mm 2mm rgba(12,71,84,.05)}
.sitestyle .col.plus{border-left:3px solid var(--green)}
.sitestyle .col.minus{border-left:3px solid #B0674C}
/* cover hero — site-style h1 with italic em accent */
.sitestyle .cover h1{font-size:30pt;letter-spacing:.2px}
.sitestyle .cover h1 em{color:var(--golds);font-style:italic}
.sitestyle .cover .sub{background:rgba(193,154,75,.18);border:1px solid rgba(231,211,166,.3);padding:1.6mm 3.4mm;border-radius:30px;display:inline-block;font-size:6.4pt;letter-spacing:2.4px;color:var(--golds);margin-bottom:4mm}
.sitestyle .epigraph{color:var(--blush);max-width:64mm}
/* thanks slide = v3 fin-sec */
.sitestyle .thanks{background:radial-gradient(120% 80% at 50% 20%,#15616E,#0C4754 55%,#06303A)}
.sitestyle .thanks .ty-h em{color:var(--golds);font-style:italic}
/* footer brandline */
.sitestyle .page:not(.cover):not(.green)::after{color:var(--gold);opacity:.7;letter-spacing:3.4px}
"""

# EDITORIAL light variation — single cream paper, dark teal accents, magazine feel
EDITORIAL_CSS = """
.editorial .page{background:#FBF6EC;padding:9mm 7mm 6mm}
.editorial .page.cover,.editorial .page.green,.editorial .thanks{background:linear-gradient(180deg,#FBF6EC,#F1E7D3)}
.editorial .page::before{display:none}
.editorial .page>*{position:relative;z-index:1}
.editorial .kicker{background:transparent;border:none;border-bottom:1px solid rgba(12,71,84,.18);color:var(--green);padding:0 0 1.2mm;border-radius:0;display:block;width:max-content;letter-spacing:2.8px}
.editorial .title{color:var(--green);font-size:21pt;line-height:1.04}
.editorial .title em{color:var(--gold-dark,#9A7630);font-style:italic}
.editorial .title-row::after{background:var(--green);height:.4mm;width:18mm}
.editorial .ic-g{stroke:var(--green)}
.editorial .cover h1,.editorial .cover .sub,.editorial .cover .reader,.editorial .epigraph{color:var(--green)}
.editorial .cover h1 em{color:var(--gold);font-style:italic}
.editorial .cover .sub{background:transparent;border:none;color:var(--green);letter-spacing:3px}
.editorial p{font-size:10.2pt;line-height:1.64;color:var(--ink)}
.editorial .advice{background:transparent;border-left:3px solid var(--green);border-right:none;border-top:none;border-bottom:none}
.editorial .col,.editorial .proto{background:#fff}
.editorial .thanks .ty-h,.editorial .thanks .ty-eyebrow,.editorial .thanks .ty-p,.editorial .thanks .ty-sig{color:var(--green)}
.editorial .thanks .ty-eyebrow{color:var(--gold)}
.editorial .thanks .ty-h em{color:var(--gold);font-style:italic}
"""

# auto-fit: any section whose content is taller than its sheet is scaled down to fit
# (paint-only transform — keeps exactly one section per page, never clips text)
FIT_JS = """
<script>addEventListener('load',function(){
 if(!document.body.classList.contains('printmode'))return;   // fill only for PDF; HTML stays natural-size
 document.querySelectorAll('.page').forEach(function(p){
   if(p.classList.contains('cover'))return;
   if(p.classList.contains('green')&&!p.classList.contains('digest'))return;
   var pi=document.createElement('div');pi.className='pi';
   while(p.firstChild)pi.appendChild(p.firstChild);
   p.appendChild(pi);
   var cs=getComputedStyle(p);
   var pad=parseFloat(cs.paddingTop)+parseFloat(cs.paddingBottom);
   var footer=p.classList.contains('green')?6:28;        // px reserved for brand mark
   var avail=p.clientHeight-pad-footer;
   var need=pi.scrollHeight;
   var s=avail/need;                       // scale content to FILL the sheet (both ways)
   if(s>1)s=Math.min(s,1.5);               // upscale short pages to kill dead gaps, capped
   if(Math.abs(s-1)>0.015)pi.style.zoom=s.toFixed(4);   // zoom re-lays-out: no clip, no hairlines
 });
});</script>"""

# ---------------------------------------------------------------- themes ------
# The CSS/SVG are authored in the green PRIMA KATYA palette. A non-green theme is
# applied as a flat color-swap over the whole document (catches CSS + inline SVG).
THEMES = {
    "green": [],   # source palette, no swap
    # warm-cream + deep petrol/teal + gold — numerology-course aesthetic (client ref)
    "teal": [
        ("#0A4A30", "#15616E"),   # mid green   -> mid teal
        ("#0B5034", "#1A6E7D"),   # header top  -> bright teal
        ("#01281A", "#0C4754"),   # deep green  -> deep teal (primary)
        ("#01160E", "#06303A"),   # deepest     -> deepest teal
        ("#1f7a4f", "#1f7a8f"),   # risk bar    -> teal
        ("#BF9C56", "#C19A4B"),   # gold        -> warm gold
        ("#E7D3A6", "#E8D49B"),   # gold light  -> warm gold light
        ("#F4EBE9", "#F6EEDF"),   # blush       -> cream
        ("#EFE3DF", "#EADDC8"),   # blush2      -> warm sand
        ("#FCFAF8", "#F8F2E7"),   # paper       -> warm ivory
        ("#1B1E1C", "#243239"),   # ink/char    -> slate
        ("#4A4640", "#4C5A61"),   # soft        -> slate soft
        ("#8A857C", "#8C969B"),   # muted       -> slate muted
        ("#E6D6D0", "#E6DAC6"),   # line        -> warm line
        ("1,40,26", "12,71,84"),       # green rgb tint  -> teal rgb
        ("191,156,86", "193,154,75"),  # gold rgb        -> gold rgb
        ("231,211,166", "232,212,155"),# gold-light rgb  -> warm gold rgb
        ("244,235,233", "246,238,223"),# blush rgb       -> cream rgb
    ],
}

def apply_theme(html_text, theme):
    for a, b in THEMES.get(theme, []):
        html_text = html_text.replace(a, b)
    return html_text

# on-screen presentation: stack the section-cards on a soft backdrop (HTML deliverable).
# @media screen only — print/PDF pagination stays untouched.
SCREEN_CSS = """
@media screen{
 html{background:#E5DECF}
 body{background:#E5DECF;display:flex;flex-direction:column;align-items:center;gap:0;padding:0}
 /* phone: full-bleed edge-to-edge cards (like a PDF), text grows to content, full size */
 .page{height:auto;min-height:0;overflow:visible;flex:0 0 auto;width:100%;max-width:560px;border-radius:0;box-shadow:none;padding:7mm 6mm 5mm}
 .page::after{margin-top:5mm}
}
/* desktop / tablet: framed cards on a backdrop */
@media screen and (min-width:600px){
 body{gap:6mm;padding:9mm 0 16mm}
 .page{border-radius:4mm;box-shadow:0 3mm 14mm rgba(20,30,30,.22)}
}
"""

# RICH variant — break up the text with stronger visual devices (numeral medallion,
# lede paragraph w/ drop-cap, bolder callouts) — for the "more visual" comparison build.
RICH_CSS = """
.rich .title-row{padding-right:16mm}
.rich .wm{top:7mm;right:5mm;width:13.5mm;height:13.5mm;font-size:13.5pt;font-weight:600;line-height:1;opacity:1;z-index:5;
 display:flex;align-items:center;justify-content:center;border:1.3px solid var(--gold);border-radius:50%;
 color:var(--green);background:radial-gradient(circle at 50% 34%,rgba(232,212,155,.7),rgba(248,242,231,.4) 70%)}
.rich p.lede{font-family:var(--serif);font-size:11.5pt;line-height:1.42;color:var(--green);margin-bottom:3mm}
.rich p.lede::first-letter{font-family:var(--serif);font-size:26pt;float:left;line-height:.8;padding:.4mm 1.6mm 0 0;color:var(--gold)}
.rich .advice{border-left-width:3px;background:linear-gradient(90deg,rgba(193,154,75,.14),rgba(193,154,75,.02))}
.rich .proto{background:linear-gradient(180deg,rgba(12,71,84,.05),#fff)}
.rich .col.plus{background:rgba(12,71,84,.07)}
.rich .col.minus{background:rgba(176,103,76,.07)}
.rich .sb-t{height:3mm}
"""
LEDE_JS = """
<script>addEventListener('load',function(){
 if(!document.body.classList.contains('rich'))return;
 document.querySelectorAll('.page').forEach(function(pg){
   var p=pg.querySelector(':scope > p'); if(p)p.classList.add('lede');
 });
});</script>"""

# PREMIUM variant — "$300–500 collectible publication" treatment (on top of rich):
# huge archetypal symbol watermark, taller display titles, premium insight callouts,
# cinematic full-bleed pause-spreads with the symbol behind the quote.
PREMIUM_CSS = """
/* huge faded archetypal symbol behind each section — depth, screenshot-worthy */
.premium .symwm{display:block;position:absolute;right:-12mm;bottom:-10mm;width:78mm;height:78mm;z-index:0;
 opacity:.05;color:var(--green);pointer-events:none}
.premium .symwm svg{width:100%;height:100%;stroke-width:.7}
.premium .page>*{position:relative;z-index:1}
.premium .symwm{z-index:0}
/* display titles — collectible-book scale & spacing */
.premium .title-row{align-items:flex-start;margin-bottom:5.5mm;padding-bottom:4mm}
.premium .title-row .title,.premium .title{font-size:18.5pt;line-height:1.04;letter-spacing:.2px}
.premium .title-row::after{width:18mm;height:.6mm}
.premium .kicker{font-size:6.4pt;letter-spacing:3.2px;margin-bottom:6mm}
.premium .ic-g{width:5.6mm;height:5.6mm}
/* premium insight callout (upgrades the advice block) */
.premium .advice{border:1px solid rgba(193,154,75,.4);border-left:2.5px solid var(--gold);border-radius:0 3mm 3mm 0;
 background:linear-gradient(120deg,rgba(193,154,75,.1),rgba(12,71,84,.03));padding:3.2mm 3.6mm;margin:3.4mm 0}
.premium .advice-l{color:var(--gold);letter-spacing:2px;font-size:6.2pt}
/* cinematic pause-spread: oneliner becomes a full emotional page with symbol behind */
.premium .feature .symwm{display:block;opacity:.08;width:120mm;height:120mm;right:-22mm;bottom:-26mm;color:var(--golds)}
.premium .feature .oneliner{font-size:18pt;line-height:1.32;max-width:74mm;margin-left:auto;margin-right:auto}
"""

def thankyou_slide():
    logo = (f'<img class="logo" src="{LOGO_WHITE}" alt="PRIMA KATYA">'
            if LOGO_WHITE else '<div class="brand">PRIMA KATYA</div>')
    return f'''<section class="page green feature thanks">
      <div class="symwm">{icon("star","sw")}</div>
      {logo}
      <div class="ty-eyebrow">Personal Blueprint</div>
      <div class="ty-h">Спасибо за доверие</div>
      <p class="ty-p">Я рада, что этот разбор теперь твой. Возвращайся к нему в поворотные моменты — пусть он будет тихой опорой, когда нужно вспомнить, кто ты есть и куда идёшь.</p>
      <div class="ty-sig">С теплом, PRIMA KATYA</div>
    </section>'''

def build_html(pages, energies, theme="green", for_pdf=False, variant="clean", style="none"):
    body = "\n".join(render_page(p, energies) for p in pages) + "\n" + thankyou_slide()
    visual = variant in ("rich", "premium")
    css = (CSS if for_pdf else (CSS + SCREEN_CSS))
    if visual: css += RICH_CSS
    if variant == "premium": css += PREMIUM_CSS
    if style in ("site", "editorial"): css += SITE_CSS
    if style == "editorial": css += EDITORIAL_CSS
    classes = []
    if for_pdf: classes.append("printmode")
    if visual: classes.append("rich")
    if variant == "premium": classes.append("premium")
    if style == "site": classes.append("sitestyle")
    if style == "editorial": classes += ["sitestyle", "editorial"]
    cls = f" class='{' '.join(classes)}'" if classes else ""
    extra = LEDE_JS if visual else ""
    html_text = (f"<!DOCTYPE html><html lang='ru'><head><meta charset='utf-8'>"
                 f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
                 f"<style>{css}</style></head>"
                 f"<body{cls}>{body}{FIT_JS}{extra}</body></html>")
    return apply_theme(html_text, theme)

def find_chrome():
    for c in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              shutil.which("google-chrome") or "", shutil.which("chromium") or ""]:
        if c and Path(c).exists(): return c
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--out", default="out/report_full.html",
                    help="output path; .html = standalone HTML (default), .pdf = headless-Chrome PDF")
    ap.add_argument("--energies", default="22,11,5,13")
    ap.add_argument("--theme", default="green", choices=list(THEMES))
    ap.add_argument("--variant", default="clean", choices=["clean", "rich", "premium"],
                    help="clean = text-forward; rich = more visual blocks; premium = collectible-book system")
    ap.add_argument("--style", default="none", choices=["none", "site", "editorial"],
                    help="site = prima_katya_landing_v3 system; editorial = light magazine variation")
    ap.add_argument("--pdf", action="store_true", help="also render a PDF next to the HTML")
    args = ap.parse_args()
    md = Path(args.md).read_text(encoding="utf-8")
    pages = parse_pages(md)
    energies = [e.strip() for e in args.energies.split(",")][:4]
    while len(energies) < 4: energies.append("")
    outp = (ROOT / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    is_pdf = outp.suffix.lower() == ".pdf"
    htmltext = build_html(pages, energies, args.theme, for_pdf=is_pdf, variant=args.variant, style=args.style)
    outp.parent.mkdir(parents=True, exist_ok=True)

    def render_pdf(html_text, pdf_path):
        chrome = find_chrome()
        if not chrome:
            raise SystemExit("No Chrome/Chromium found for PDF render.")
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "r.html"; f.write_text(html_text, encoding="utf-8")
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--no-first-run", "--no-default-browser-check", "--no-pdf-header-footer",
                            "--virtual-time-budget=4000", "--run-all-compositor-stages-before-draw",
                            f"--print-to-pdf={pdf_path}", f.as_uri()], capture_output=True, timeout=120)

    if is_pdf:
        render_pdf(htmltext, outp)
    else:
        outp.write_text(htmltext, encoding="utf-8")
        if args.pdf:
            render_pdf(build_html(pages, energies, args.theme, for_pdf=True, variant=args.variant, style=args.style), outp.with_suffix(".pdf"))
    print(f"pages parsed: {len(pages)}  theme={args.theme}  ->  {outp}  ({outp.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
