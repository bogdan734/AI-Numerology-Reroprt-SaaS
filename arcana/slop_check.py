"""Anti-slop linter for generated report sections.

Operationalizes the stop-slop skill (~/.claude/skills/stop-slop): scans the
LLM output for the predictable-AI patterns the master prompt tries to prevent,
so slop is caught before a report ships. Bilingual (EN + RU) because we draft
in Russian and deliver in English.

Use:
    from arcana.slop_check import scan_section
    report = scan_section(section.to_dict())   # -> {flags, score, ...}
"""

from __future__ import annotations

import re

# (label, regex) — case-insensitive. Kept conservative to avoid false positives
# on legitimately warm prose; these are the high-signal slop tells.
THROAT_CLEARING = [
    ("throat-clearing (en)", r"\bhere'?s (the thing|what|why|how)\b|\bthe truth is\b|\bit turns out\b|\bit'?s worth noting\b"),
    ("throat-clearing (ru)", r"\bдело в том,? что\b|\bправда в том\b|\bстоит отметить\b|\bважно понимать\b"),
]
BINARY_CONTRAST = [
    ("binary contrast (en)", r"\bnot (just )?\w+[ ,]+(it'?s|but)\b|\bthe question isn'?t\b|\bisn'?t the problem\b"),
    ("binary contrast (ru)", r"\bне\s+\w+,?\s+а\b|\bдело не в\b|\bвопрос не в том\b|\bэто не \w+,? это\b"),
]
DRAMATIC_FRAGMENT = [
    ("dramatic fragment (en)", r"\bthat'?s it\.\s+that'?s the\b"),
    ("dramatic fragment (ru)", r"\bвот и всё\b|\bточка\.\s|\bи всё\.\s"),
]
HOLLOW = [
    ("hollow permission", r"\band that'?s (ok|okay)\b|\bи это нормально\b"),
    ("ai cliche", r"\bdelve\b|\btapestry\b|\bembrace your journey\b|\btestament to\b|\bunlock(s|ing)?\b"),
]
ADVERB_INTENSIFIERS = [
    "really", "just", "literally", "truly", "genuinely", "simply", "actually",
    "deeply", "fundamentally", "очень", "просто", "буквально", "по-настоящему",
    "действительно", "на самом деле",
]

_ALL = THROAT_CLEARING + BINARY_CONTRAST + DRAMATIC_FRAGMENT + HOLLOW


def _section_text(section: dict) -> str:
    parts = [section.get("headline", ""), section.get("lede", ""),
             *section.get("body", []), section.get("pull_quote", ""),
             section.get("practice", "")]
    return "\n".join(parts)


def scan_text(text: str) -> dict:
    flags: list[dict] = []
    low = text.lower()

    for label, pattern in _ALL:
        for m in re.finditer(pattern, low, flags=re.IGNORECASE):
            flags.append({"type": label, "match": text[m.start():m.end()].strip()})

    intens = [w for w in ADVERB_INTENSIFIERS
              if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low)]
    if intens:
        flags.append({"type": "adverb/intensifier", "match": ", ".join(sorted(set(intens)))})

    # The em-dash is standard Russian punctuation («ты — тот, кто…»), so only an
    # extreme pile-up is a slop tell. The stop-slop "no em dashes" rule is
    # English-specific and would be wrong to enforce on RU text.
    em_dashes = text.count("—") + text.count(" -- ")
    em_penalty = 1 if em_dashes > 8 else 0

    # Density score 0-10: starts at 10, each flag chips away.
    score = max(0, 10 - len(flags) - em_penalty)
    return {
        "flags": flags,
        "flag_count": len(flags),
        "em_dashes": em_dashes,
        "score": score,
        "clean": len(flags) == 0,
    }


def scan_section(section: dict) -> dict:
    result = scan_text(_section_text(section))
    result["zone"] = section.get("zone")
    result["arcana"] = section.get("arcana")
    return result


def scan_report(sections: list[dict]) -> dict:
    per = [scan_section(s) for s in sections]
    total_flags = sum(p["flag_count"] for p in per)
    avg = round(sum(p["score"] for p in per) / max(1, len(per)), 1)
    return {
        "sections": per,
        "total_flags": total_flags,
        "avg_score": avg,
        "clean": total_flags == 0,
    }
