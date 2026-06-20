# Skills used / useful for this project

These are Claude Code skills (and agents) worth invoking at the matching phase.
They are available in the environment — invoke by name when the task fits.

## Already integrated
- **stop-slop** — anti-AI-slop rules baked into `prompts/master_system.md` +
  `arcana/slop_check.py` linter + `--fix-slop` revision pass. See README.

## Website / EU launch (new scope)
- **claude-seo:seo-hreflang** — multilingual hreflang for the EU site (auto +
  manual language switch). Directly relevant.
- **claude-seo:seo-geo** — AI-search / regional visibility (EU).
- **claude-seo:seo-audit**, **claude-seo:seo-technical** — site health, CWV.
- **marketing-skills:copywriting** — landing copy (hero, value prop, CTA).
- **marketing-skills:cro** + **signup** + **popups** — convert visitors → buyers.
- **marketing-skills:pricing** — price presentation for the report.
- **marketing-skills:emails** — post-purchase + newsletter sequences (the email
  list is an explicit product goal).
- **marketing-skills:marketing-psychology** — premium framing.
- **ui-ux-pro-max** — landing + mobile-presentation UI polish.
- **color-expert** — premium palette (violet+gold already in the PDF).

## Engineering discipline (Day 5 + ongoing)
- **superpowers:writing-plans**, **superpowers:test-driven-development**,
  **superpowers:verification-before-completion** — for the payment + i18n work.
- **security-review** + **testing-* (webhook/JWT)** — verify the Lemon Squeezy
  webhook signature before go-live.
- **anthropic-skills:pdf** — deeper PDF tooling if layout grows.

## Note
Skills are invoked per-task, not "installed" as dependencies. This file is the
map of which to reach for and when, so the right one gets used at each phase.
