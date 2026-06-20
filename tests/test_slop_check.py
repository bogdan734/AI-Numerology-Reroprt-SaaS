"""Tests for the anti-slop linter (stop-slop skill, operationalized)."""

from arcana.slop_check import scan_section, scan_text


class TestScanText:
    def test_clean_text_scores_high(self):
        r = scan_text("Ты мыслишь фактами и держишь голову холодной. "
                      "Люди это чувствуют.")
        assert r["clean"] is True
        assert r["flag_count"] == 0
        assert r["score"] == 10

    def test_catches_ru_binary_contrast(self):
        r = scan_text("Это не наказание, это шанс.")
        assert any("binary contrast" in f["type"] for f in r["flags"])
        assert r["clean"] is False

    def test_catches_en_binary_contrast(self):
        r = scan_text("The question isn't talent, it's discipline.")
        assert any("binary contrast" in f["type"] for f in r["flags"])

    def test_catches_intensifiers_both_langs(self):
        r = scan_text("Это просто работает и really matters.")
        kinds = [f["type"] for f in r["flags"]]
        assert "adverb/intensifier" in kinds

    def test_catches_ai_cliche(self):
        r = scan_text("Let's delve into this tapestry.")
        assert any("ai cliche" in f["type"] for f in r["flags"])

    def test_russian_em_dash_not_penalized(self):
        # Normal RU punctuation — should stay clean, high score.
        txt = "Ты — тот, кто держит баланс. Партнёр — человек глубины."
        r = scan_text(txt)
        assert r["clean"] is True
        assert r["score"] == 10


class TestScanSection:
    def test_carries_zone_and_arcana(self):
        section = {"zone": "personality", "arcana": 8, "headline": "ok",
                   "lede": "ok", "body": ["clean line"], "pull_quote": "q",
                   "practice": "do it"}
        r = scan_section(section)
        assert r["zone"] == "personality"
        assert r["arcana"] == 8
