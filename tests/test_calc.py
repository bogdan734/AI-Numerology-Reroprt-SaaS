"""Tests for the Ladini calculation engine.

Every formula example here is taken verbatim from the client's formula PDFs
in ~/Desktop/ПРОЕКТ 1 (1:1 verification).
"""

import datetime as dt

import pytest

from arcana.calc import (
    Zone,
    calculate,
    first_number,
    fourth_number,
    fifth_number,
    reduce_to_arcana,
    reduce_to_digit,
    second_number,
    seventh_number,
    sixth_number,
    third_number,
)


class TestReduction:
    def test_arcana_in_range_unchanged(self):
        for n in range(1, 23):
            assert reduce_to_arcana(n) == n

    def test_arcana_above_22_digit_summed(self):
        assert reduce_to_arcana(23) == 5
        assert reduce_to_arcana(29) == 11
        assert reduce_to_arcana(31) == 4

    def test_arcana_multi_step(self):
        # 1999 -> 28 -> 10
        assert reduce_to_arcana(1999) == 10

    def test_digit_reduction(self):
        assert reduce_to_digit(9) == 9
        assert reduce_to_digit(26) == 8
        assert reduce_to_digit(1988) == 8  # 26 -> 8

    def test_rejects_non_positive(self):
        with pytest.raises(ValueError):
            reduce_to_arcana(0)
        with pytest.raises(ValueError):
            reduce_to_digit(0)


class TestFormulasFromClientPdfExamples:
    def test_first_personal_number(self):
        # PDF examples: 26->8, 22->22, 13->13, 30->3
        assert first_number(dt.date(1990, 1, 26)) == 8
        assert first_number(dt.date(1990, 1, 22)) == 22
        assert first_number(dt.date(1990, 1, 13)) == 13
        assert first_number(dt.date(1990, 1, 30)) == 3

    def test_second_is_month(self):
        assert second_number(dt.date(1990, 12, 1)) == 12
        assert second_number(dt.date(1990, 1, 1)) == 1

    def test_third_year_number(self):
        # PDF example: 1988 -> 26 -> 8 (single-digit reduction)
        assert third_number(dt.date(1988, 1, 1)) == 8
        assert third_number(dt.date(1999, 1, 1)) == 1  # 28 -> 10 -> 1

    def test_fourth_karma(self):
        # PDF examples: 8+5+8=21; 10+12+9=31 -> 4
        assert fourth_number(8, 5, 8) == 21
        assert fourth_number(10, 12, 9) == 4

    def test_fifth_career(self):
        # PDF example: 8+5+8+21=42 -> 6
        assert fifth_number(8, 5, 8, 21) == 6

    def test_sixth_relationships(self):
        # PDF example: 6+21=27 -> 9
        assert sixth_number(6, 21) == 9

    def test_seventh_health_equals_first(self):
        assert seventh_number(8) == 8


class TestCalculate:
    def test_pdf_running_example_chain(self):
        # The PDFs share one running example: First=8, Second=5, Third=8
        # => birth date 26.05.1988
        m = calculate(dt.date(1988, 5, 26))
        assert m.personality == 8
        assert m.destiny == 5
        assert m.finance == 8
        assert m.karma == 21
        assert m.career == 6
        assert m.relationships == 9
        assert m.health == 8

    def test_zone_arcana_covers_all_seven_zones(self):
        zones = calculate(dt.date(1988, 5, 26)).zone_arcana()
        assert set(zones) == set(Zone)
        assert all(1 <= a <= 22 for a in zones.values())

    def test_all_dates_stay_in_range(self):
        d = dt.date(1900, 1, 1)
        while d.year < 2026:
            m = calculate(d)
            assert all(1 <= a <= 22 for a in m.zone_arcana().values()), d
            assert 1 <= m.finance <= 9, d
            d += dt.timedelta(days=97)
