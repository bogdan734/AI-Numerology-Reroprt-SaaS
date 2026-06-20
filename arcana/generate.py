"""Day-3 stage: turn deterministic (zone, arcana) notes into living EN prose.

Pipeline per section:
    RU source notes  ->  master system prompt + подача overlay  ->  Claude
    ->  structured JSON section (eyebrow/headline/lede/body/pull_quote/practice)

Design choices:
  - Each section is generated independently so the client can review and tweak
    before the full прогонка (their explicit request).
  - Results are cached on disk (out/cache/) keyed by content+style+model, so
    re-runs and review cycles don't re-spend tokens.
  - Runs without an API key in mock mode, producing clearly-labeled placeholder
    sections so the whole pipeline is demonstrable end to end.
"""

from __future__ import annotations

import hashlib
import json
import os
import textwrap
from dataclasses import asdict, dataclass
from pathlib import Path

from .calc import Matrix, Zone
from .kb import ZONE_TITLES_RU, gather

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
CACHE_DIR = ROOT / "out" / "cache"


def _load_dotenv() -> None:
    """Load KEY=VALUE lines from a project-root .env into os.environ (no deps).

    Existing environment variables win, so an explicit `export` overrides .env.
    """
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_dotenv()

# Sonnet 4.6 = strong prose at a sane per-report cost (~7 sections/report).
# Bump to claude-opus-4-8 for max-quality calibration runs if needed.
DEFAULT_MODEL = "claude-sonnet-4-6"
MASTER_SYSTEM = (PROMPTS / "master_system.md").read_text(encoding="utf-8")

# Output language. We draft/review in Russian (client reviews in RU), then flip
# to "en" for the final product. The JSON field NAMES stay English either way;
# only the field VALUES change language.
LANG_DIRECTIVES = {
    "ru": (
        "Output language: RUSSIAN. The source notes are also Russian, but they "
        "are rough material — do NOT copy or lightly paraphrase them. Rewrite "
        "into vivid, living Russian that sounds written for this one person. "
        "Address the reader as «ты». The JSON keys stay in English; all VALUES "
        "in Russian. For 'eyebrow', use the Russian zone name."
    ),
    "en": (
        "Output language: ENGLISH. The source notes are in Russian — transmute "
        "their meaning, never translate literally; all Russian phrasing and "
        "idioms must vanish. Address the reader as 'you'. JSON keys and all "
        "values in English."
    ),
}
DEFAULT_LANG = "ru"  # draft/review phase; switch to "en" for final delivery

# Reader gender → grammatical-gender instruction. Russian (and most EU languages)
# gender verbs/adjectives, so "neutral" reads awkwardly; we collect gender and
# write to it. "x"/None falls back to neutral phrasing.
GENDER_DIRECTIVES = {
    "male": "The reader is a man. Use masculine grammatical forms throughout "
            "(e.g. «ты сделал», «ты готов»).",
    "female": "The reader is a woman. Use feminine grammatical forms throughout "
              "(e.g. «ты сделала», «ты готова»).",
    "x": "Reader gender is unspecified. Avoid gendered verb/adjective forms; "
         "rephrase to stay neutral.",
}


def _personalization_directive(name: str | None, gender: str | None) -> str:
    parts = [GENDER_DIRECTIVES.get(gender or "x", GENDER_DIRECTIVES["x"])]
    if name:
        parts.append(
            f"The reader's name is {name}. You MAY address them by name at most "
            f"ONCE in this section, and only where it lands naturally (a strong "
            f"opening or turn). Many sections should not use the name at all — "
            f"across the whole report it should appear only 2–3 times total, "
            f"never forced into every paragraph."
        )
    return " ".join(parts)

# styles.py lives in prompts/ (not a package) — load it explicitly
import importlib.util as _ilu

_spec = _ilu.spec_from_file_location("_styles", PROMPTS / "styles.py")
_styles = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_styles)
STYLES = _styles.STYLES
DEFAULT_STYLE = _styles.DEFAULT_STYLE
SHORTLIST = _styles.SHORTLIST


@dataclass
class Section:
    zone: str
    arcana: int
    eyebrow: str
    headline: str
    lede: str
    body: list[str]
    pull_quote: str
    practice: str
    style: str
    lang: str = DEFAULT_LANG
    mock: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _build_user_message(zone: Zone, arcana: int, sources: dict[str, str]) -> str:
    blocks = []
    for key, text in sources.items():
        blocks.append(f"[source: {key}]\n{text.strip()}")
    joined = "\n\n".join(blocks)
    return textwrap.dedent(f"""\
        Zone: {ZONE_TITLES_RU[zone]}
        Major Arcana number for this reader: {arcana}

        Raw interpretation notes (Russian) for this exact (zone, arcana) cell.
        Transmute their meaning into the report section. Keep every concrete
        detail; change only the language and the voice.

        ----- NOTES -----
        {joined}
        ----- END NOTES -----
        """)


def _cache_key(zone, arcana, sources, style, model, lang, name, gender) -> str:
    payload = json.dumps(
        {"z": zone.value, "a": arcana, "s": sources, "st": style,
         "m": model, "l": lang, "n": name or "", "g": gender or ""},
        ensure_ascii=False, sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _extract_json(text: str) -> dict:
    """Pull the JSON object out of a model reply, tolerating code fences."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object in model reply: {text[:200]!r}")
    return json.loads(text[start:end + 1])


def _mock_section(zone, arcana, sources, style, lang) -> Section:
    """Offline placeholder so the pipeline runs without an API key."""
    first_src = next(iter(sources.values()), "")
    hint = " ".join(first_src.split())[:90]
    return Section(
        zone=zone.value,
        arcana=arcana,
        eyebrow=f"Your {zone.value.replace('_', ' ').title()}",
        headline=f"Arcana {arcana} — [mock]",
        lede="[MOCK OUTPUT — no API key set. Real prose appears here once "
             "ANTHROPIC_API_KEY is configured.]",
        body=[f"Style: {STYLES[style]['label']}. Source seed: {hint}…"],
        pull_quote="[mock pull quote]",
        practice="[mock practice]",
        style=style,
        lang=lang,
        mock=True,
    )


def generate_section(
    zone: Zone,
    arcana: int,
    sources: dict[str, str],
    *,
    style: str = DEFAULT_STYLE,
    model: str = DEFAULT_MODEL,
    lang: str = DEFAULT_LANG,
    name: str | None = None,
    gender: str | None = None,
    use_cache: bool = True,
) -> Section:
    if not sources:
        raise ValueError(f"No source material for {zone.value}/{arcana}")
    if style not in STYLES:
        raise ValueError(f"Unknown style {style!r}; choose from {list(STYLES)}")
    if lang not in LANG_DIRECTIVES:
        raise ValueError(f"Unknown lang {lang!r}; choose from {list(LANG_DIRECTIVES)}")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = _cache_key(zone, arcana, sources, style, model, lang, name, gender)
    cache_file = CACHE_DIR / f"{key}.json"
    if use_cache and cache_file.exists():
        return Section(**json.loads(cache_file.read_text(encoding="utf-8")))

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    # Treat an unset key OR the .env.example placeholder as "no key" -> mock mode
    if not api_key or "paste" in api_key or not api_key.startswith("sk-ant-"):
        return _mock_section(zone, arcana, sources, style, lang)

    import anthropic

    system = (
        f"{MASTER_SYSTEM}\n\n# Output language\n{LANG_DIRECTIVES[lang]}"
        f"\n\n# Reader\n{_personalization_directive(name, gender)}"
        f"\n\n# Voice for this report\n{STYLES[style]['prompt']}"
    )
    client = anthropic.Anthropic(api_key=api_key)
    resp = client.messages.create(
        model=model,
        max_tokens=1500,
        system=system,
        messages=[{"role": "user",
                   "content": _build_user_message(zone, arcana, sources)}],
    )
    data = _extract_json("".join(
        b.text for b in resp.content if getattr(b, "type", None) == "text"
    ))
    section = Section(
        zone=zone.value,
        arcana=arcana,
        eyebrow=data["eyebrow"],
        headline=data["headline"],
        lede=data["lede"],
        body=list(data["body"]),
        pull_quote=data["pull_quote"],
        practice=data["practice"],
        style=style,
        lang=lang,
    )
    cache_file.write_text(json.dumps(section.to_dict(), ensure_ascii=False,
                                     indent=1), encoding="utf-8")
    return section


def revise_section(section: Section, flags: list[dict], *,
                   model: str = DEFAULT_MODEL) -> Section:
    """Second pass: rewrite a section to remove specific slop flags.

    Only the flagged patterns change; facts, structure, voice and language stay.
    Mock/keyless mode returns the section unchanged.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not flags or not api_key or "paste" in api_key or not api_key.startswith("sk-ant-"):
        return section

    import anthropic

    issues = "\n".join(f"- {f['type']}: \"{f['match']}\"" for f in flags)
    instruction = (
        "Rewrite the JSON section below to remove these AI-slop patterns, "
        "keeping the same facts, structure, voice and language:\n"
        f"{issues}\n\n"
        "Especially: replace every «это не X, это Y» / «не X, а Y» binary "
        "contrast with a direct statement, and delete filler intensifiers "
        "(просто, буквально, очень, по-настоящему / just, really, truly). "
        "Return ONLY the corrected JSON, same keys.\n\n"
        f"{json.dumps(section.to_dict(), ensure_ascii=False)}"
    )
    client = anthropic.Anthropic(api_key=api_key)
    resp = client.messages.create(
        model=model, max_tokens=1500,
        system="You are a precise line editor. Output only valid JSON.",
        messages=[{"role": "user", "content": instruction}],
    )
    data = _extract_json("".join(
        b.text for b in resp.content if getattr(b, "type", None) == "text"))
    return Section(
        zone=section.zone, arcana=section.arcana,
        eyebrow=data.get("eyebrow", section.eyebrow),
        headline=data.get("headline", section.headline),
        lede=data.get("lede", section.lede),
        body=list(data.get("body", section.body)),
        pull_quote=data.get("pull_quote", section.pull_quote),
        practice=data.get("practice", section.practice),
        style=section.style, lang=section.lang,
    )


def generate_report(
    matrix: Matrix,
    *,
    style: str = DEFAULT_STYLE,
    model: str = DEFAULT_MODEL,
    lang: str = DEFAULT_LANG,
    name: str | None = None,
    gender: str | None = None,
    use_cache: bool = True,
    fix_slop: bool = False,
) -> list[Section]:
    """Generate every zone section for one reader, in report order.

    With fix_slop=True, each section is scanned and, if flagged, passed through
    one revision pass (the stop-slop loop). Costs one extra API call per
    flagged section, so it is opt-in.
    """
    from .slop_check import scan_section

    sections = []
    for zone, info in gather(matrix).items():
        if not info["sources"]:
            continue  # coverage gap — handled/flagged separately
        sec = generate_section(
            zone, info["arcana"], info["sources"],
            style=style, model=model, lang=lang,
            name=name, gender=gender, use_cache=use_cache,
        )
        if fix_slop and not sec.mock:
            flags = scan_section(sec.to_dict())["flags"]
            if flags:
                sec = revise_section(sec, flags, model=model)
        sections.append(sec)
    return sections
