"""Tests for the Day-3 generation pipeline (mock mode — no API calls)."""

import datetime as dt

import pytest

from arcana.calc import Zone, calculate
from arcana.generate import (
    STYLES,
    _extract_json,
    generate_report,
    generate_section,
)
from arcana.kb import gather


@pytest.fixture(autouse=True)
def _force_mock(monkeypatch):
    """Keep the generation tests offline regardless of a live .env key."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")


class TestJsonExtraction:
    def test_plain_object(self):
        assert _extract_json('{"a": 1}') == {"a": 1}

    def test_with_code_fence_and_prose(self):
        reply = 'Here you go:\n```json\n{"a": 1, "b": [2,3]}\n```\nDone.'
        assert _extract_json(reply) == {"a": 1, "b": [2, 3]}

    def test_no_object_raises(self):
        with pytest.raises(ValueError):
            _extract_json("no json here")


class TestMockGeneration:
    def setup_method(self):
        self.info = gather(calculate(dt.date(1988, 5, 26)))[Zone.PERSONALITY]

    def test_section_has_full_contract(self):
        s = generate_section(Zone.PERSONALITY, self.info["arcana"],
                             self.info["sources"], use_cache=False)
        assert s.mock is True
        assert s.eyebrow and s.headline and s.lede
        assert isinstance(s.body, list) and s.body
        assert s.pull_quote and s.practice
        assert s.style in STYLES

    def test_unknown_style_rejected(self):
        with pytest.raises(ValueError):
            generate_section(Zone.PERSONALITY, 8, {"x": "y"}, style="nope")

    def test_empty_sources_rejected(self):
        with pytest.raises(ValueError):
            generate_section(Zone.PERSONALITY, 8, {}, use_cache=False)


class TestFullReport:
    def test_all_covered_zones_generate(self):
        matrix = calculate(dt.date(1988, 5, 26))
        sections = generate_report(matrix, use_cache=False)
        # running example fills all 7 zones
        assert len(sections) == 7
        assert {s.zone for s in sections} == {z.value for z in Zone}
