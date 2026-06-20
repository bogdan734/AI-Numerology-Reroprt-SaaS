# ARCANA REPORT / PRIMA ✦ KATYA — HANDOFF BRIEF
> Paste into a fresh chat to continue. Code: `~/Desktop/Projects/arcana-report`.
> Source/KB: `~/Desktop/ПРОЕКТ 1/`. Deploy instructions: `DEPLOY.md`.

## WHO / WHAT
**Bohdan Havryliuk** (AI/full-stack) building solo for client **Katerina Приймак**.
Product: automated SaaS selling personalized **Matrix of Destiny** (Ladini, 22 Major
Arcana) numerology reports. Brand = **PRIMA ✦ KATYA**, product = **Personal Blueprint**.

Flow:

    landing → pay → enter data → calc → AI writes reading → branded HTML → email

Reports written in buyer's site language (EN primary launch; draft/review RU).
Payment: **Lemon Squeezy** at launch (Paddle = ~1 day swap; webhook isolated).

## CURRENT VISUAL SYSTEM (locked with client)
- **Theme:** **teal** — `#0C4754` deep teal · `#15616E` mid teal · `#06303A` deepest ·
  cream paper `#F8F2E7` · sand `#F0E8D4` · gold `#C19A4B` / `#E8D49B`.
- **Type:** Cormorant Garamond (serif, headers + italic gold em-accents) +
  Manrope (sans, body/UI). Brand-licensed **LT Superior** declared as primary sans
  with Manrope fallback.
- **Logo:** official PRIMA ✦ KATYA wordmark (no custom stars). White + green PNGs
  in `landing/img/brand/`, base64-embedded into the report HTML.

## STATE — BUILT & WORKING

### Landing (`landing/`)
- `index.html` — **main, deploy this.** Previous sales-structured landing
  (hero / problem / reveal-pin / looks / matte / how / author / proof / wall /
  guarantee / offer / faq / final), grafted with v3 visual treatment
  (gold-pill eyebrows, italic gold em, gradient gold CTAs, teal palette,
  mobile font bump). Says **30 страниц**, real teal phone-mockup previews.
- `index-light.html` — variation: light cream hero + teal H1. Optional alt.
- `index-v3-backup.html` — pristine v3 sales layout from client (reference;
  do not deploy). Now also carries the synced overlay.
- `index-oldsales-backup.html` — pre-graft snapshot of the previous landing
  (rollback point).
- `report.html` — copy of the canonical report, served by the same static host
  for the "Look inside" preview.
- `img/brand/logo_white.png`, `img/brand/logo_green.png` — official wordmarks.
- `img/report/*.png` — phone-aspect cover + page1/2/3/16 previews,
  re-rendered from the current teal output (cache-busted with `?v=6`).

### Report (`out/report_teal.html`)
- **Canonical buyer-facing artifact.** Standalone HTML, ~85 KB. Fonts via Google
  Fonts CDN; logos embedded base64. 30 sections + final thank-you slide.
- One section = one full-bleed card on phone (no side gutters).
- Mobile (`@media max-width:600px`) body type bumped — body 11pt, advice/proto
  10pt, headings 18pt, kicker 7pt.
- Thank-you slide: teal hero gradient + logo + "Спасибо за доверие" + signature.

### Renderer (`scripts/render_full_report.py`)
- Parses page-split markdown → outputs **standalone HTML** by default
  (`--out x.pdf` or `--pdf` flag → PDF via headless Chrome).
- Flags:
  - `--theme green | teal` (palette; `green` = original PRIMA KATYA, `teal` = current).
  - `--variant clean | rich | premium` (typographic density / visual layering).
  - `--style none | site | editorial` (system overlay: `site` = mirrors landing;
    `editorial` = light magazine variation).
- Symbol system replaced cheap pictograms (no hearts/dollars/people/brains/bulbs)
  with luxury sacred-geometry line-art (spiral, key, portal, mountain, labyrinth,
  sun, moon, path, compass, 8-rayed star).
- Per-card "fit" only runs in print mode — screen keeps natural height so text
  never gets shrunk/clipped on phones.

### Calc + KB + AI (unchanged from prior brief)
- `arcana/calc.py` — 7 formulas (1:1 with client PDFs).
- `kb/interpretations.json` — 208 blocks (lookup `arcana/kb.py`).
- `arcana/generate.py` + `prompts/master_system.md` + `prompts/styles.py` —
  voice = modern_coach, RU + EN, anti-slop. **Still emits the 7-zone format,
  not v3 page-split markdown** — see "BUILD NEXT".
- `prompts/megaprompt_v3.md` — client 30-page parametric spec the renderer is
  built against.

### Tests
- `pytest -q` — 34 green, offline (mock when no API key).

## LOCKED DECISIONS
- Brand: **PRIMA ✦ KATYA**, product **Personal Blueprint**.
- Voice: **modern_coach**. Form of address: «ты».
- Inputs at launch: name, birth_date (D/M/Y), gender, email. No place/time/free-text.
- Payment: **Lemon Squeezy**.
- Output to buyers: **HTML** (not PDF). 30 sections + thank-you. Page count on the
  landing reads **30 страниц / 30 pages** to match.
- Palette: **teal system** (above). Green theme kept as `--theme green` for fallback.

## WHAT'S NEXT / NEEDS APPROVAL

**MVP launch path (no backend yet):**
1. Pick hero — main (`index.html`) vs light variation (`index-light.html`).
2. Confirm copy/price/checkout link (Lemon Squeezy product live).
3. Deploy `landing/` to Cloudflare Pages / Netlify / Vercel (see `DEPLOY.md` §2).
4. Wire domain + HTTPS.
5. Sell. Generate each buyer's report manually with `render_full_report.py`,
   email `out/report_<buyer>.html` as attachment (`DEPLOY.md` §4).

**Open product decisions (still need client input):**
- Arcana 1–2 gap for zone 2 (Destiny) & zone 3 (Finance) — source docs start at 3.
- OCR pending: 2 scanned PDFs (Портрет Личности; Блок финансов).
- Real testimonials/photos/videos, policy pages for the site placeholders.
- v3 `rod_pattern_seed` / risk-program logic — confirm how Kate derives them.
- i18n scope beyond EN + RU (DE/FR/ES/IT/PL?) — each needs a `LANG_DIRECTIVES` entry.

**Build next (post-MVP, in order of leverage):**
- Upgrade `generate.py` → v3 30-page page-split markdown → wire into
  `render_full_report.py` for end-to-end on autopilot. Biggest unlock.
- Lemon Squeezy live webhook (`app.py /webhooks/payment`) → `run_order()` →
  HTML to SMTP. After `generate.py` upgrade.
- Site i18n auto-detect + manual switch, report-language binding,
  GDPR email consent.
- Regional SEO (hreflang/geo) for EU.

## FILE MAP
```
arcana/                      calc.py · kb.py · generate.py · pdf.py · email_send.py · pipeline.py · slop_check.py
app.py                       FastAPI: /api/preview · /api/orders · /webhooks/payment
prompts/                     master_system.md (voice + anti-slop) · styles.py · megaprompt_v3.md (30-page spec)
scripts/render_full_report.py  renderer (HTML default, PDF optional; --theme/--variant/--style)
landing/                     index.html (deploy) + variations + report.html + img/{brand,report,…}
out/                         report_teal.html (canonical artifact) · example_igor_22111994.md (reference)
templates/                   report.html.j2 + report.css (legacy 7-zone, used by old pipeline)
kb/interpretations.json      208-block grid
tests/                       34 tests (pytest -q)
DEPLOY.md  HANDOFF.md  README.md  SKILLS.md
.env.example                 ANTHROPIC_API_KEY, SMTP_*, payment webhook secret
```

## HOW TO RUN
```bash
cd ~/Desktop/Projects/arcana-report
source .venv/bin/activate           # or: pip install -e ".[dev]"
pytest -q                           # 34 tests

# regenerate canonical report
python3 scripts/render_full_report.py out/example_igor_22111994.md \
  --out out/report_teal.html --theme teal --variant clean

# preview landing + report locally
python3 -m http.server 8123 --directory landing
# → http://localhost:8123/index.html
# → http://localhost:8123/report.html
```

Deploy: see **`DEPLOY.md`** — single source of truth.
