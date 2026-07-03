"""Instelbare regels van het Keizersysteem.

Alle bedragen die als vaste fractie in de opdracht staan (2/3, 1/3, ½) worden hier als
exacte `Fraction` bewaard, niet als float. Dat is geen stijlkeuze voor de lol: de
herberekening in `scoring.py` vergelijkt rangordes tussen iteraties om een vast punt te
herkennen, en drijvende-kommagetallen zouden daar op termijn valse verschillen kunnen
opleveren.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Literal

SonnebornBergerBasis = Literal["bordpunten", "keizerpunten"]


@dataclass(frozen=True, slots=True)
class KeizerConfig:
    # Schaal voor de waardecijfers: rang 1 krijgt startwaarde, elke plek erna stap minder,
    # met een bodem op minimumwaarde zodra het bereik "op" is.
    startwaarde: int = 40
    stap: int = 1
    minimumwaarde: int = 24

    remise_fractie: Fraction = Fraction(1, 2)
    bye_fractie: Fraction = Fraction(2, 3)
    afgemeld_fractie: Fraction = Fraction(1, 3)
    afwezig_fractie: Fraction = Fraction(0)
    extern_fractie: Fraction = Fraction(1)

    # Vrij invulbare afwezigheidscodes (bv. {"Zk": Fraction(1, 3)} voor ziekmelding).
    # Elke sleutel wordt automatisch een extra kolom in de ranglijsttabel.
    extra_afwezigheidscodes: dict[str, Fraction] = field(default_factory=dict)

    max_iteraties: int = 50
    # None = elke iteratie herwaardeert alle rondes. Bij een rondenummer N: rondes < N
    # bevriezen op hun laatst-berekende waardecijfers, alleen rondes >= N blijven meelopen.
    volledige_herwaardering_vanaf_ronde: int | None = None

    sonneborn_berger_basis: SonnebornBergerBasis = "bordpunten"

    # Bepaalt zowel de weergavevolgorde als, essentieel, de volgorde waarin plekken (en dus
    # waardecijfers) bij een gelijke stand worden uitgedeeld tijdens elke iteratie.
    tiebreak_volgorde: tuple[str, ...] = (
        "punten",
        "sonneborn_berger",
        "bordpunten",
        "waardecijfer",
        "gewonnen",
        "naam",
        "id",
    )

    def waardecijfer_op_rang(self, rang: int) -> int:
        """rang is 1-based; rang 1 is de koploper."""
        ruw = self.startwaarde - self.stap * (rang - 1)
        return max(ruw, self.minimumwaarde)

    def fractie_voor_solo(self, solo_type: str) -> Fraction:
        from keizersysteem.model import SoloType  # lokaal om cirkelimport te vermijden

        vast = {
            SoloType.VRIJ: self.bye_fractie,
            SoloType.AFGEMELD: self.afgemeld_fractie,
            SoloType.AFWEZIG: self.afwezig_fractie,
            SoloType.EXTERN: self.extern_fractie,
        }
        if solo_type in vast:
            return vast[solo_type]
        if solo_type in self.extra_afwezigheidscodes:
            return self.extra_afwezigheidscodes[solo_type]
        raise KeyError(f"onbekende solo-uitslag: {solo_type!r}")

    def naar_json(self) -> dict[str, Any]:
        return {
            "startwaarde": self.startwaarde,
            "stap": self.stap,
            "minimumwaarde": self.minimumwaarde,
            "remise_fractie": str(self.remise_fractie),
            "bye_fractie": str(self.bye_fractie),
            "afgemeld_fractie": str(self.afgemeld_fractie),
            "afwezig_fractie": str(self.afwezig_fractie),
            "extern_fractie": str(self.extern_fractie),
            "extra_afwezigheidscodes": {
                code: str(fractie) for code, fractie in self.extra_afwezigheidscodes.items()
            },
            "max_iteraties": self.max_iteraties,
            "volledige_herwaardering_vanaf_ronde": self.volledige_herwaardering_vanaf_ronde,
            "sonneborn_berger_basis": self.sonneborn_berger_basis,
            "tiebreak_volgorde": list(self.tiebreak_volgorde),
        }

    @staticmethod
    def van_json(data: dict[str, Any]) -> KeizerConfig:
        return KeizerConfig(
            startwaarde=data["startwaarde"],
            stap=data["stap"],
            minimumwaarde=data["minimumwaarde"],
            remise_fractie=Fraction(data["remise_fractie"]),
            bye_fractie=Fraction(data["bye_fractie"]),
            afgemeld_fractie=Fraction(data["afgemeld_fractie"]),
            afwezig_fractie=Fraction(data["afwezig_fractie"]),
            extern_fractie=Fraction(data["extern_fractie"]),
            extra_afwezigheidscodes={
                code: Fraction(waarde)
                for code, waarde in data.get("extra_afwezigheidscodes", {}).items()
            },
            max_iteraties=data["max_iteraties"],
            volledige_herwaardering_vanaf_ronde=data["volledige_herwaardering_vanaf_ronde"],
            sonneborn_berger_basis=data["sonneborn_berger_basis"],
            tiebreak_volgorde=tuple(data["tiebreak_volgorde"]),
        )
