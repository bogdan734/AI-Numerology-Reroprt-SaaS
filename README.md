# Personal Blueprint — AI Numerology Report SaaS

> Full-stack solo build of a premium **AI-generated personal report** product.
> Landing page → checkout → date-of-birth math → AI-written reading →
> branded standalone HTML delivered to the buyer's inbox.
>
> Stack: Python · FastAPI · Anthropic Claude · Jinja2 · headless Chrome PDF · SMTP.
> Shipped end-to-end by one person — calculation engine, knowledge base, AI prompts,
> renderer, brand system, landing, ops docs.

<p align="center">
  <img src="docs/showcase/screen_01.jpg" width="32%">
  <img src="docs/showcase/screen_02.jpg" width="32%">
  <img src="docs/showcase/screen_03.jpg" width="32%">
</p>

---

## What it does

```
visitor → landing → checkout → name + birth date + email
        → arcana calculator → KB lookup → Claude rewrites → branded HTML
        → standalone email attachment (logos embedded, fonts CDN-served)
```

A 30-section **Personal Blueprint** — emerald/teal premium publication system —
built per buyer in seconds. Voice locked as `modern_coach`. Anti-slop filter
(prompt + linter). RU + EN.

---

## Screens

### Landing
Sales-structured page in the locked teal/cream/gold brand system
(Cormorant Garamond + LT Superior). Real phone-mockup previews, video reviews,
14-day guarantee, FAQ, layered offer.

<p align="center">
  <img src="docs/showcase/screen_04.jpg" width="48%">
  <img src="docs/showcase/screen_05.jpg" width="48%">
</p>
<p align="center">
  <img src="docs/showcase/screen_06.jpg" width="48%">
  <img src="docs/showcase/screen_07.jpg" width="48%">
</p>

### Report (what buyers receive)
30 phone-format section cards: cover, energetic profile, per-arcana energy +
plus/minus column chips, finances, relationships, health, mission, lineage,
risk meter, daily protocol, codex, digest, thank-you slide.

<p align="center">
  <img src="docs/showcase/screen_08.jpg" width="32%">
  <img src="docs/showcase/screen_09.jpg" width="32%">
  <img src="docs/showcase/screen_10.jpg" width="32%">
</p>
<p align="center">
  <img src="docs/showcase/screen_11.jpg" width="32%">
  <img src="docs/showcase/screen_12.jpg" width="32%">
  <img src="docs/showcase/screen_13.jpg" width="32%">
</p>

### Visual system
Sacred-geometry line-art symbol set (spiral · key · portal · mountain ·
labyrinth · sun · moon · path · compass · 8-rayed star). Full-bleed teal
hero-gradient covers. White cards on warm sand. Italic gold em-accents.

<p align="center">
  <img src="docs/showcase/screen_14.jpg" width="32%">
  <img src="docs/showcase/screen_15.jpg" width="32%">
  <img src="docs/showcase/screen_16.jpg" width="32%">
</p>

### More
<p align="center">
  <img src="docs/showcase/screen_17.jpg" width="32%">
  <img src="docs/showcase/screen_18.jpg" width="32%">
  <img src="docs/showcase/screen_19.jpg" width="32%">
</p>
<p align="center">
  <img src="docs/showcase/screen_20.jpg" width="32%">
  <img src="docs/showcase/screen_21.jpg" width="32%">
  <img src="docs/showcase/screen_22.jpg" width="32%">
</p>

> Walkthrough video: `docs/showcase/demo.mov` (excluded from git for size;
> available in the release bundle).

---

## Tech

| Layer | Choice | Why |
|---|---|---|
| Calculation engine | Pure Python (`arcana/calc.py`) | Deterministic, no API risk, 1:1 with source PDFs, fully testable. |
| Knowledge base | 208 hand-digitized blocks (`kb/interpretations.json`) | No RAG / no hallucination — AI only paraphrases looked-up notes into prose. |
| AI generation | Anthropic Claude (Sonnet 4.6 default; Opus 4.8 calibration) | Per-section structured output (eyebrow / headline / lede / body / pull-quote / practice). Disk cache. Offline mock. Anti-slop linter + `--fix-slop`. |
| Report HTML | Jinja2 + custom CSS + base64-embedded brand assets | Single ~85 KB file you can email. Works on any phone. |
| PDF (optional) | Headless Chrome `--print-to-pdf` | No native WeasyPrint deps required. |
| Backend | FastAPI (`app.py`) | `/api/preview`, `/api/orders`, `/webhooks/payment` (signature-verified). |
| Email | SMTP — branded HTML + attachment; dry-run when creds absent. |
| Payments | Lemon Squeezy at launch (Paddle swap = ~1 day; webhook module isolated). |
| Hosting | Static `landing/` on Cloudflare Pages / Netlify / Vercel / nginx. |
| Tests | 34 pytest, offline (mock when no API key). |

---

## Quick start

```bash
git clone <this repo> personal-blueprint && cd personal-blueprint
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env        # ANTHROPIC_API_KEY, SMTP_*, payment webhook secret

pytest -q                    # 34 tests, offline

# Generate the canonical buyer-facing report (standalone HTML)
python3 scripts/render_full_report.py out/example_igor_22111994.md \
  --out out/report_teal.html --theme teal --variant clean

# Preview the landing locally
python3 -m http.server 8123 --directory landing
# → http://localhost:8123/index.html
```

Full hosting + integration guide: **[`DEPLOY.md`](DEPLOY.md)**.
Project state + decisions + what's next: **[`HANDOFF.md`](HANDOFF.md)**.

---

## Renderer flags

```bash
python3 scripts/render_full_report.py <source.md> --out <path.html>
  --theme   green | teal              # palette (teal = current brand)
  --variant clean | rich | premium    # typographic density / visual layering
  --style   none  | site | editorial  # overlay system (site = mirrors landing)
  --pdf                               # also emit PDF next to the HTML
```

---

## Layout

```
arcana/                 calc · kb · generate · pdf · email · pipeline · slop_check
app.py                  FastAPI: /api/preview · /api/orders · /webhooks/payment
prompts/                master_system.md (voice + anti-slop) · styles.py · megaprompt_v3.md
scripts/render_full_report.py    renderer (HTML default, PDF optional)
landing/                static site (deploy this) + img/{brand, report, …}
out/                    canonical report HTML + reference markdown
templates/              legacy 7-zone Jinja templates (used by old pipeline)
kb/interpretations.json 208-block grid
tests/                  34 tests
docs/showcase/          portfolio screens + walkthrough video
DEPLOY.md  HANDOFF.md   ops + state docs
```

---

## What I solved end-to-end

- Reverse-engineered the calculation system from scanned source PDFs and
  digitized 208 interpretation blocks into a queryable grid.
- Built a deterministic engine so the AI never invents facts — it only rephrases
  looked-up notes into the client's voice.
- Designed and implemented the brand system: palette, typography, sacred-geometry
  symbol set, hero / cover / card / chip / advice / protocol / risk-meter /
  timeline / digest / thank-you slide components.
- Single-file standalone HTML deliverable — fonts via CDN, logos base64,
  full-bleed phone layout, mobile font bump, auto-fit for PDF mode.
- Wrote anti-slop guardrails (prompt rules + linter + `--fix-slop`) so the
  output reads like a person, not an LLM.
- Shipped FastAPI backend with signature-verified payment webhook and an
  isolated payment-provider module (Lemon Squeezy ↔ Paddle = ~1 day swap).
- Authored go-live docs (`DEPLOY.md`) so the client can host without me.

---

## License

[MIT](LICENSE) © 2026 Bohdan Havryliuk

> The 22-arcana calculation system, brand mark, and source interpretation
> texts belong to the client. This repository is shared as a portfolio
> reference; do not redistribute client content.

---

## Contact

Built solo end-to-end. Reach me on whichever platform you found this:
project structure, prompt design, brand systems, AI-in-product wiring,
end-to-end SaaS, Python / FastAPI / static frontends.
