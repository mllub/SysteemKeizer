"""Domeinmodel: spelers, partijen, rondes en de competitie die ze bundelt.

Alles hier is onveranderlijk. Een competitie "wijzigen" betekent altijd een nieuwe
Competitie-waarde terugkrijgen; niets wordt in-place aangepast. Dat maakt de rest van
het systeem (scoring, opslag) een stuk makkelijker te redeneren over.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from enum import StrEnum

from keizersysteem.config import KeizerConfig


class Kleur(StrEnum):
    WIT = "wit"
    ZWART = "zwart"

    @property
    def tegenover(self) -> Kleur:
        return Kleur.ZWART if self is Kleur.WIT else Kleur.WIT


class Uitslag(StrEnum):
    """Bordresultaat, uitgedrukt in kleuren zodat het los staat van wie welke speler is."""

    WIT_WINT = "wit_wint"
    REMISE = "remise"
    ZWART_WINT = "zwart_wint"


class SoloType:
    """Codes voor niet-gepaarde uitkomsten.

    De vier hieronder hebben een vaste fractie in KeizerConfig. Clubspecifieke
    varianten (bv. een aparte code voor ziekmelding) zijn gewoon een andere string
    die als sleutel voorkomt in ``config.extra_afwezigheidscodes``.
    """

    VRIJ = "vrij"
    AFGEMELD = "afgemeld"
    AFWEZIG = "afwezig"
    EXTERN = "extern"


@dataclass(frozen=True, slots=True)
class Player:
    id: str
    naam: str
    seed: int | None = None
    """Optionele startsterkte (bv. Elo) om de volgorde vóór ronde 1 op te baseren."""


@dataclass(frozen=True, slots=True)
class Partij:
    wit_id: str
    zwart_id: str
    uitslag: Uitslag

    def __post_init__(self) -> None:
        if self.wit_id == self.zwart_id:
            raise ValueError(f"speler {self.wit_id!r} kan niet tegen zichzelf spelen")

    def tegenstander_van(self, speler_id: str) -> str:
        if speler_id == self.wit_id:
            return self.zwart_id
        if speler_id == self.zwart_id:
            return self.wit_id
        raise KeyError(f"speler {speler_id!r} zat niet in deze partij")

    def kleur_van(self, speler_id: str) -> Kleur:
        if speler_id == self.wit_id:
            return Kleur.WIT
        if speler_id == self.zwart_id:
            return Kleur.ZWART
        raise KeyError(f"speler {speler_id!r} zat niet in deze partij")


@dataclass(frozen=True, slots=True)
class SoloUitslag:
    speler_id: str
    type: str


@dataclass(frozen=True, slots=True)
class Ronde:
    nummer: int
    partijen: tuple[Partij, ...] = ()
    solo: tuple[SoloUitslag, ...] = ()

    def deelnemers(self) -> set[str]:
        ids: set[str] = set()
        for partij in self.partijen:
            ids.add(partij.wit_id)
            ids.add(partij.zwart_id)
        for solo in self.solo:
            ids.add(solo.speler_id)
        return ids


def _slugify(naam: str) -> str:
    kaal = unicodedata.normalize("NFKD", naam).encode("ascii", "ignore").decode("ascii")
    kaal = re.sub(r"[^a-zA-Z0-9]+", "-", kaal).strip("-").lower()
    return kaal or "speler"


def genereer_speler_id(bestaande_ids: Iterable[str], naam: str) -> str:
    """Leidt een stabiele, leesbare id af van een naam en maakt 'm uniek t.o.v. bestaande_ids."""
    basis = _slugify(naam)
    bezet = set(bestaande_ids)
    if basis not in bezet:
        return basis
    volgnummer = 2
    while f"{basis}-{volgnummer}" in bezet:
        volgnummer += 1
    return f"{basis}-{volgnummer}"


@dataclass(frozen=True, slots=True)
class Competitie:
    naam: str
    spelers: tuple[Player, ...] = ()
    rondes: tuple[Ronde, ...] = ()
    config: KeizerConfig = field(default_factory=KeizerConfig)

    def met_speler(self, naam: str, seed: int | None = None) -> Competitie:
        nieuwe_id = genereer_speler_id((p.id for p in self.spelers), naam)
        nieuwe_speler = Player(id=nieuwe_id, naam=naam, seed=seed)
        return replace(self, spelers=(*self.spelers, nieuwe_speler))

    def met_ronde(self, ronde: Ronde) -> Competitie:
        bekende_ids = {p.id for p in self.spelers}
        deelnemers = [partij.wit_id for partij in ronde.partijen]
        deelnemers += [partij.zwart_id for partij in ronde.partijen]
        deelnemers += [solo.speler_id for solo in ronde.solo]

        onbekend = set(deelnemers) - bekende_ids
        if onbekend:
            raise ValueError(f"onbekende speler(s) in ronde {ronde.nummer}: {sorted(onbekend)}")
        if len(deelnemers) != len(set(deelnemers)):
            raise ValueError(f"een speler komt dubbel voor in ronde {ronde.nummer}")

        overig = [r for r in self.rondes if r.nummer != ronde.nummer]
        overig.append(ronde)
        overig.sort(key=lambda r: r.nummer)
        return replace(self, rondes=tuple(overig))

    def speler(self, speler_id: str) -> Player:
        for p in self.spelers:
            if p.id == speler_id:
                return p
        raise KeyError(f"onbekende speler: {speler_id!r}")
