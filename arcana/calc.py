"""Matrix of Destiny (Ladini system) calculation engine.

Formulas verified 1:1 against the client's formula PDFs (~/Desktop/ПРОЕКТ 1):

    First   (Personality)   = birth day, reduced to 1-22
    Second  (Destiny)       = birth month (1-12)
    Third   (Finance)       = digit_sum(birth year), reduced to a SINGLE digit 1-9
    Fourth  (Karma)         = First + Second + Third, reduced to 1-22
    Fifth   (Career)        = First + Second + Third + Fourth, reduced to 1-22
    Sixth   (Relationships) = Fifth + Fourth, reduced to 1-22
    Seventh (Health)        = First (per client decision 2026-06-12: main health
                              arcana = the birth-day arcana; folder 7 holds the
                              minus-position interpretations)

Note the two distinct reduction rules: the Year/Finance number reduces to one
digit (1-9), everything else reduces to the 1-22 Arcana range.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from enum import Enum


class Zone(str, Enum):
    PERSONALITY = "personality"      # 1: Личность
    DESTINY = "destiny"              # 2: Предназначение
    FINANCE = "finance"              # 3: Финансы — денежный код
    KARMA = "karma"                  # 4: Карма
    CAREER = "career"                # 5: Карьера и таланты
    RELATIONSHIPS = "relationships"  # 6: Отношения и партнёрство
    HEALTH = "health"                # 7: Здоровье


def reduce_to_arcana(n: int) -> int:
    """Reduce a positive integer to the 1-22 range by repeated digit-summing."""
    if n < 1:
        raise ValueError(f"Expected a positive integer, got {n}")
    while n > 22:
        n = sum(int(d) for d in str(n))
    return n


def reduce_to_digit(n: int) -> int:
    """Reduce a positive integer to a single digit (1-9) by repeated digit-summing."""
    if n < 1:
        raise ValueError(f"Expected a positive integer, got {n}")
    while n > 9:
        n = sum(int(d) for d in str(n))
    return n


def first_number(birth_date: _dt.date) -> int:
    """Personality: day of birth, reduced to 1-22."""
    return reduce_to_arcana(birth_date.day)


def second_number(birth_date: _dt.date) -> int:
    """Destiny: month of birth (1-12, already in range)."""
    return birth_date.month


def third_number(birth_date: _dt.date) -> int:
    """Finance / Year Number: digit-sum of birth year, reduced to ONE digit (1-9)."""
    return reduce_to_digit(sum(int(d) for d in str(birth_date.year)))


def fourth_number(first: int, second: int, third: int) -> int:
    """Karma: First + Second + Third, reduced to 1-22."""
    return reduce_to_arcana(first + second + third)


def fifth_number(first: int, second: int, third: int, fourth: int) -> int:
    """Career: First + Second + Third + Fourth, reduced to 1-22."""
    return reduce_to_arcana(first + second + third + fourth)


def sixth_number(fifth: int, fourth: int) -> int:
    """Relationships: Fifth + Fourth, reduced to 1-22."""
    return reduce_to_arcana(fifth + fourth)


def seventh_number(first: int) -> int:
    """Health: main arcana = the First (birth-day) number, per client decision."""
    return first


@dataclass(frozen=True)
class Matrix:
    """Full calculation result for one birth date."""

    birth_date: _dt.date
    personality: int
    destiny: int
    finance: int
    karma: int
    career: int
    relationships: int
    health: int

    def zone_arcana(self) -> dict[Zone, int]:
        """Mapping (zone -> arcana) for interpretation lookup."""
        return {
            Zone.PERSONALITY: self.personality,
            Zone.DESTINY: self.destiny,
            Zone.FINANCE: self.finance,
            Zone.KARMA: self.karma,
            Zone.CAREER: self.career,
            Zone.RELATIONSHIPS: self.relationships,
            Zone.HEALTH: self.health,
        }


def calculate(birth_date: _dt.date) -> Matrix:
    """Calculate the full matrix for a birth date."""
    first = first_number(birth_date)
    second = second_number(birth_date)
    third = third_number(birth_date)
    fourth = fourth_number(first, second, third)
    fifth = fifth_number(first, second, third, fourth)
    sixth = sixth_number(fifth, fourth)
    seventh = seventh_number(first)
    return Matrix(
        birth_date=birth_date,
        personality=first,
        destiny=second,
        finance=third,
        karma=fourth,
        career=fifth,
        relationships=sixth,
        health=seventh,
    )
