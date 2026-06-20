# DEPLOY — PRIMA ✦ KATYA / Personal Blueprint

Two artifacts to ship:

1. **Landing site** — `landing/index.html` + assets in `landing/img/`.
2. **Report HTML** — `out/report_teal.html` (sent to the buyer; bundled standalone, fonts via CDN).

Both are static. No backend required for the MVP launch (FastAPI in `app.py` is optional — see §6).

---

## 1. Local preview (sanity check before deploy)

```bash
cd ~/Desktop/Projects/arcana-report
python3 -m http.server 8123 --directory landing
```

Open:
- http://localhost:8123/index.html        — main landing (deploy this)
- http://localhost:8123/index-light.html   — light-hero variation (optional)
- http://localhost:8123/index-v3-backup.html — clean v3 reference (do not deploy)
- http://localhost:8123/report.html        — report preview (what buyers receive)

---

## 2. Production hosting — pick ONE

### Option A — Cloudflare Pages (recommended, free, custom domain, CDN)
1. Push the repo to GitHub.
2. Cloudflare dashboard → **Pages → Create → Connect Git** → pick the repo.
3. Build settings:
   - **Build command:** *(leave empty)*
   - **Output directory:** `landing`
4. Add custom domain in Pages → **Custom domains** → CNAME provided.

### Option B — Netlify
- Drag `landing/` into https://app.netlify.com/drop, or connect repo with publish dir = `landing`.
- Add custom domain in Site settings → Domains.

### Option C — Vercel
- `vercel --prod` from project root, project root set to `landing`.

### Option D — any static host (Hostinger, Beget, plain VPS with nginx)
- Copy `landing/*` to web root (e.g. `/var/www/primakatya/`).
- nginx site block:
  ```nginx
  server {
    listen 80;
    server_name primakatya.com;
    root /var/www/primakatya;
    index index.html;
  }
  ```
- For HTTPS: `certbot --nginx -d primakatya.com`.

---

## 3. Domain + DNS
- Buy domain (Namecheap, Cloudflare Registrar, Reg.ru, etc.).
- Point DNS to chosen host — Pages/Netlify give exact records.
- SSL provisions automatically on Cloudflare/Netlify/Vercel (≤15 min).

---

## 4. Sending the report to buyers (manual MVP)

Until autopilot is wired (§6), the flow is:

1. Buyer pays via the landing's checkout (Lemon Squeezy / Paddle — your account).
2. Webhook (or manual export from the payment dashboard) gives you: name, birth date, email.
3. Generate the report:
   ```bash
   python3 scripts/render_full_report.py out/example_igor_22111994.md \
     --out out/report_<buyer>.html --theme teal --variant clean
   ```
   *(Once the AI step emits v3 page-split markdown, replace the source `.md` with the buyer's reading.)*
4. Email the HTML as an attachment. It is **fully standalone** — logos base64-embedded, fonts via Google CDN.

---

## 5. What to deploy

```
landing/
├── index.html               ← main site (deploy)
├── index-light.html         ← optional variation
├── index-v3-backup.html     ← reference, do not deploy
├── index-oldsales-backup.html ← rollback point, do not deploy
├── report.html              ← report preview shown on the landing
└── img/
    ├── brand/               ← official PRIMA ✦ KATYA wordmarks
    ├── report/              ← phone-mockup previews
    └── kate-*.jpg           ← author photos

out/
├── report_teal.html         ← canonical report buyers receive
└── example_igor_22111994.md ← reference source
```

Do **not** deploy `*.md`, `scripts/`, `arcana/`, `kb/`, `tests/`, or any `*-backup.html`.

---

## 6. Optional — autopilot backend (FastAPI in `app.py`)

For pay → auto-generate → auto-email:

```bash
pip install -e ".[dev]"
cp .env.example .env        # add ANTHROPIC_API_KEY, SMTP_*, payment webhook secret
uvicorn app:app --host 0.0.0.0 --port 8000
```

Then:
- Expose `/webhooks/payment` to Lemon Squeezy / Paddle (verify signature on the way in).
- Set `MAIL_FROM`, `SMTP_HOST/PORT/USER/PASSWORD` in `.env` (no SMTP = dry-run, drops `.txt` files in `out/`).
- `arcana/pipeline.py run_order()` is the end-to-end function. It still emits the **old 7-zone PDF**; needs `generate.py` upgraded to v3 page-split markdown before it can feed `render_full_report.py`. Tracked in HANDOFF.md.

For MVP launch, skip §6. Sell, generate manually with §4, switch to autopilot later.

---

## 7. Quick deploy checklist

- [ ] `landing/index.html` opens and looks right in the browser.
- [ ] `out/report_teal.html` opens and looks right on a real phone.
- [ ] Domain bought + DNS pointed.
- [ ] Static host configured with `landing/` as web root.
- [ ] HTTPS active.
- [ ] Checkout (Lemon Squeezy / Paddle) link on the landing points to a live product.
- [ ] Test purchase end-to-end (real card, refund after).
- [ ] Email template ready with `report_teal.html` as attachment.

---

## 8. Useful commands

```bash
# Regenerate the report from the example markdown (canonical output)
python3 scripts/render_full_report.py out/example_igor_22111994.md \
  --out out/report_teal.html --theme teal --variant clean

# Also produce a PDF version next to it
python3 scripts/render_full_report.py out/example_igor_22111994.md \
  --out out/report_teal.html --theme teal --variant clean --pdf

# Variant zoo (kept for experimentation, not required for ship)
#   --variant clean | rich | premium
#   --style   none  | site | editorial
#   --theme   green | teal

# Tests (offline, no API key required)
pytest -q
```
