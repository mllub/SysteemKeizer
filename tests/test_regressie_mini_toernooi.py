"""Regressie-anker: een 4-speler, 2-ronde toernooitje dat met de hand is
doorgerekend. Als deze test ooit faalt is dat een signaal om de uitkomst opnieuw
handmatig na te rekenen voordat je de verwachte waarden hier aanpast -- niet om ze
zomaar bij te werken naar wat de code toevallig teruggeeft.

Handmatige berekening (startwaarde 40, stap 1, beide rondes tellen mee in elke
iteratie van de herberekening):

Iteratie 1 -- volgorde vóór ronde 1 is alfabetisch: Aad, Bram, Cor, Daan (40/39/38/37).
  Ronde 1: Aad wint van Bram (+39), Cor wint van Daan (+37).
  Ronde 2: Aad-Cor remise (Aad +19, Cor +20), Bram wint van Daan (+37).
  Totaal: Aad 58, Cor 57, Bram 37, Daan 0 -> nieuwe volgorde Aad, Cor, Bram, Daan.

Iteratie 2 -- waarden 40/39/38/37 voor Aad/Cor/Bram/Daan.
  Ronde 1: Aad wint van Bram (+38), Cor wint van Daan (+37).
  Ronde 2: Aad-Cor remise (Aad +19.5, Cor +20), Bram wint van Daan (+37).
  Totaal: Aad 57.5, Cor 57, Bram 37, Daan 0 -> zelfde volgorde als iteratie 2 inzette:
  vast punt bereikt na 2 iteraties.
"""

from __future__ import annotations

from fractions import Fraction

from keizersysteem.model import Competitie, Partij, Ronde, Uitslag
from keizersysteem.scoring import bereken_stand
from keizersysteem.standings import bouw_tabel


def test_hand_doorgerekend_mini_toernooi() -> None:
    competitie = Competitie(naam="Mini-toernooi")
    for naam in ("Aad", "Bram", "Cor", "Daan"):
        competitie = competitie.met_speler(naam)
    ids = {p.naam: p.id for p in competitie.spelers}

    ronde1 = Ronde(
        nummer=1,
        partijen=(
            Partij(ids["Aad"], ids["Bram"], Uitslag.WIT_WINT),
            Partij(ids["Cor"], ids["Daan"], Uitslag.WIT_WINT),
        ),
    )
    ronde2 = Ronde(
        nummer=2,
        partijen=(
            Partij(ids["Aad"], ids["Cor"], Uitslag.REMISE),
            Partij(ids["Bram"], ids["Daan"], Uitslag.WIT_WINT),
        ),
    )
    competitie = competitie.met_ronde(ronde1).met_ronde(ronde2)

    stand = bereken_stand(competitie.spelers, competitie.rondes, competitie.config)

    assert stand.iteraties == 2
    volgorde = [s.naam for s in stand.spelers]
    assert volgorde == ["Aad", "Cor", "Bram", "Daan"]

    per_naam = {s.naam: s for s in stand.spelers}
    assert per_naam["Aad"].punten == Fraction(115, 2)
    assert per_naam["Cor"].punten == Fraction(57)
    assert per_naam["Bram"].punten == Fraction(37)
    assert per_naam["Daan"].punten == Fraction(0)

    assert per_naam["Aad"].waardecijfer == 40
    assert per_naam["Cor"].waardecijfer == 39
    assert per_naam["Bram"].waardecijfer == 38
    assert per_naam["Daan"].waardecijfer == 37

    def _bord(naam: str) -> tuple[int, int, int]:
        s = per_naam[naam]
        return (s.gewonnen, s.remise, s.verloren)

    assert _bord("Aad") == (1, 1, 0)
    assert _bord("Cor") == (1, 1, 0)
    assert _bord("Bram") == (1, 0, 1)
    assert _bord("Daan") == (0, 0, 2)

    assert per_naam["Aad"].bordpunten == Fraction(3, 2)
    assert per_naam["Cor"].bordpunten == Fraction(3, 2)
    assert per_naam["Bram"].bordpunten == Fraction(1)
    assert per_naam["Daan"].bordpunten == Fraction(0)

    assert per_naam["Aad"].sonneborn_berger == Fraction(7, 4)
    assert per_naam["Cor"].sonneborn_berger == Fraction(3, 4)
    assert per_naam["Bram"].sonneborn_berger == Fraction(0)
    assert per_naam["Daan"].sonneborn_berger == Fraction(0)

    tabel = bouw_tabel(stand, competitie.config)
    percentages = {rij.naam: rij.perc for rij in tabel}
    assert percentages == {
        "Aad": Fraction(75),
        "Cor": Fraction(75),
        "Bram": Fraction(50),
        "Daan": Fraction(0),
    }
