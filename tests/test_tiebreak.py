from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

import pytest

from keizersysteem.tiebreak import rangschik


@dataclass(frozen=True, slots=True)
class _Stub:
    id: str
    naam: str
    waardecijfer: int
    gewonnen: int
    punten: Fraction
    bordpunten: Fraction
    sonneborn_berger: Fraction


def test_sorteert_eerst_op_punten() -> None:
    a = _Stub("a", "A", 40, 1, Fraction(10), Fraction(1), Fraction(0))
    b = _Stub("b", "B", 39, 1, Fraction(20), Fraction(1), Fraction(0))
    volgorde = [s.id for s in rangschik([a, b], ("punten", "naam", "id"))]
    assert volgorde == ["b", "a"]


def test_valt_bij_gelijke_punten_terug_op_naam() -> None:
    a = _Stub("z", "Zeta", 40, 0, Fraction(10), Fraction(0), Fraction(0))
    b = _Stub("y", "Alfa", 39, 0, Fraction(10), Fraction(0), Fraction(0))
    volgorde = [s.naam for s in rangschik([a, b], ("punten", "naam", "id"))]
    assert volgorde == ["Alfa", "Zeta"]


def test_id_is_het_absolute_sluitstuk_voor_een_totale_ordening() -> None:
    a = _Stub("a", "Zelfde", 40, 0, Fraction(0), Fraction(0), Fraction(0))
    b = _Stub("b", "Zelfde", 40, 0, Fraction(0), Fraction(0), Fraction(0))
    volgorde = [s.id for s in rangschik([b, a], ("punten", "naam", "id"))]
    assert volgorde == ["a", "b"]


def test_onbekende_sleutel_geeft_een_duidelijke_fout() -> None:
    with pytest.raises(KeyError):
        rangschik([], ("onzin",))
