"""Eén plek die bepaalt in welke volgorde spelers bij gelijke stand komen te staan.

Dit is geen cosmetische kwestie: `scoring.py` gebruikt exact dezelfde volgorde om bij
elke iteratie van de herberekening plekken (en dus waardecijfers) uit te delen. Zonder
een sluitende, totale ordening zou die toekenning bij een gelijke stand willekeurig zijn
en de hele herberekening niet-deterministisch maken.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol


class HeeftTiebreakVelden(Protocol):
    """Alleen leesbare velden nodig -- frozen dataclasses voldoen hier structureel aan
    (een `@property` i.p.v. een gewone annotatie voorkomt dat mypy ook schrijftoegang eist)."""

    @property
    def id(self) -> str: ...
    @property
    def naam(self) -> str: ...
    @property
    def waardecijfer(self) -> int: ...
    @property
    def gewonnen(self) -> int: ...
    @property
    def punten(self) -> Any: ...
    @property
    def bordpunten(self) -> Any: ...
    @property
    def sonneborn_berger(self) -> Any: ...


@dataclass(frozen=True, slots=True)
class _Veld:
    extractie: Callable[[HeeftTiebreakVelden], Any]
    hoger_is_beter: bool = True


_REGISTER: dict[str, _Veld] = {
    "punten": _Veld(lambda s: s.punten),
    "sonneborn_berger": _Veld(lambda s: s.sonneborn_berger),
    "bordpunten": _Veld(lambda s: s.bordpunten),
    "waardecijfer": _Veld(lambda s: s.waardecijfer),
    "gewonnen": _Veld(lambda s: s.gewonnen),
    "naam": _Veld(lambda s: s.naam, hoger_is_beter=False),
    "id": _Veld(lambda s: s.id, hoger_is_beter=False),
}


def beschikbare_sleutels() -> frozenset[str]:
    return frozenset(_REGISTER)


def sorteersleutel(volgorde: Sequence[str]) -> Callable[[HeeftTiebreakVelden], tuple[Any, ...]]:
    onbekend = set(volgorde) - _REGISTER.keys()
    if onbekend:
        raise KeyError(f"onbekende tiebreak-sleutel(s): {sorted(onbekend)}")

    def sleutel(speler: HeeftTiebreakVelden) -> tuple[Any, ...]:
        onderdelen: list[Any] = []
        for naam in volgorde:
            veld = _REGISTER[naam]
            waarde = veld.extractie(speler)
            onderdelen.append(-waarde if veld.hoger_is_beter else waarde)
        return tuple(onderdelen)

    return sleutel


def rangschik(
    spelers: Sequence[HeeftTiebreakVelden], volgorde: Sequence[str]
) -> list[HeeftTiebreakVelden]:
    return sorted(spelers, key=sorteersleutel(volgorde))
