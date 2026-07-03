"""De kern van het systeem: van rondes + config naar een geconvergeerde ranglijst.

Het cruciale inzicht (bevestigd door de bronnen) is dat er per iteratie maar één
actuele waardecijferset bestaat, afgeleid van de huidige totaalstand. Die set wordt
losgelaten op *alle* rondes tegelijk -- ook de oudste. Dat verschuift de totalen, dus de
rangorde, dus de volgende waardecijferset. We herhalen dat tot de rangorde niet meer
beweegt (een vast punt) of geven het expliciet op als dat binnen `max_iteraties` niet
lukt, met een aparte melding als we een oscillatie herkennen in plaats van gokken.

Alles hier is een pure functie van zijn argumenten -- geen bestand, geen klok, geen
verborgen state. Dat maakt hem rechtstreeks testbaar en herbruikbaar door zowel de CLI
als de pairing-module.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from keizersysteem.config import KeizerConfig
from keizersysteem.model import Kleur, Player, Ronde, SoloType, Uitslag
from keizersysteem.tiebreak import rangschik


class NietGeconvergeerd(RuntimeError):
    """De herberekening vond geen vast punt binnen de toegestane iteraties."""


@dataclass(frozen=True, slots=True)
class SpelerTotalen:
    id: str
    naam: str
    waardecijfer: int
    punten: Fraction
    bordpunten: Fraction
    sonneborn_berger: Fraction
    gespeeld: int
    gewonnen: int
    remise: int
    verloren: int
    afgezegd: int
    solo_tellingen: dict[str, int]
    laatste_kleur: Kleur | None
    kleurbalans: int


@dataclass(frozen=True, slots=True)
class StandResultaat:
    spelers: tuple[SpelerTotalen, ...]  # al gerangschikt, beste eerst
    iteraties: int


def startvolgorde(spelers: Sequence[Player]) -> list[str]:
    """Volgorde vóór er ook maar één partij gespeeld is: seed (hoog eerst) gaat voor,
    de rest volgt alfabetisch. Zodra er resultaten zijn telt alleen de behaalde stand nog
    mee -- dit is puur om ronde 1 en de allereerste iteratie op gang te helpen."""

    def sleutel(p: Player) -> tuple[int, int, str, str]:
        heeft_seed = 0 if p.seed is not None else 1
        seed_omgekeerd = -p.seed if p.seed is not None else 0
        return (heeft_seed, seed_omgekeerd, p.naam, p.id)

    return [p.id for p in sorted(spelers, key=sleutel)]


def bereken_stand(
    spelers: Sequence[Player], rondes: Sequence[Ronde], config: KeizerConfig
) -> StandResultaat:
    grens = config.volledige_herwaardering_vanaf_ronde
    bevroren: dict[str, int] = {}
    if grens is not None:
        vroege_rondes = [r for r in rondes if r.nummer < grens]
        if vroege_rondes:
            deel = _fixed_point(spelers, vroege_rondes, config, bevroren={}, grens=None)
            bevroren = {s.id: s.waardecijfer for s in deel.spelers}
    return _fixed_point(spelers, rondes, config, bevroren=bevroren, grens=grens)


def _fixed_point(
    spelers: Sequence[Player],
    rondes: Sequence[Ronde],
    config: KeizerConfig,
    bevroren: dict[str, int],
    grens: int | None,
) -> StandResultaat:
    huidige_volgorde = tuple(startvolgorde(spelers))
    gezien = {huidige_volgorde}

    for iteratie in range(1, config.max_iteraties + 1):
        live_waarden = {
            speler_id: config.waardecijfer_op_rang(rang)
            for rang, speler_id in enumerate(huidige_volgorde, start=1)
        }

        def waarde_van(
            speler_id: str, ronde_nummer: int, _live: dict[str, int] = live_waarden
        ) -> int:
            if grens is not None and ronde_nummer < grens and speler_id in bevroren:
                return bevroren[speler_id]
            return _live[speler_id]

        totalen = _bereken_totalen(spelers, rondes, waarde_van, live_waarden, config)
        nieuwe_volgorde = tuple(
            s.id for s in rangschik(list(totalen.values()), config.tiebreak_volgorde)
        )

        if nieuwe_volgorde == huidige_volgorde:
            return StandResultaat(
                spelers=tuple(totalen[speler_id] for speler_id in nieuwe_volgorde),
                iteraties=iteratie,
            )
        if nieuwe_volgorde in gezien:
            raise NietGeconvergeerd(
                f"rangorde oscilleert zonder vast punt te bereiken (na {iteratie} iteraties)"
            )
        gezien.add(nieuwe_volgorde)
        huidige_volgorde = nieuwe_volgorde

    raise NietGeconvergeerd(f"geen vast punt gevonden binnen {config.max_iteraties} iteraties")


def _bereken_totalen(
    spelers: Sequence[Player],
    rondes: Sequence[Ronde],
    waarde_van: Callable[[str, int], int],
    weergave_waarden: dict[str, int],
    config: KeizerConfig,
) -> dict[str, SpelerTotalen]:
    ids = [p.id for p in spelers]
    punten: dict[str, Fraction] = dict.fromkeys(ids, Fraction(0))
    bordpunten: dict[str, Fraction] = dict.fromkeys(ids, Fraction(0))
    gespeeld = dict.fromkeys(ids, 0)
    gewonnen = dict.fromkeys(ids, 0)
    remise = dict.fromkeys(ids, 0)
    verloren = dict.fromkeys(ids, 0)
    afgezegd = dict.fromkeys(ids, 0)
    solo_tellingen: dict[str, dict[str, int]] = {i: {} for i in ids}
    kleur_geschiedenis: dict[str, list[tuple[int, Kleur]]] = {i: [] for i in ids}
    resultaten_tegen: dict[str, list[tuple[str, Fraction]]] = {i: [] for i in ids}

    for ronde in rondes:
        for partij in ronde.partijen:
            wit_waarde = waarde_van(partij.wit_id, ronde.nummer)
            zwart_waarde = waarde_van(partij.zwart_id, ronde.nummer)
            if partij.uitslag is Uitslag.WIT_WINT:
                wit_score, zwart_score = Fraction(1), Fraction(0)
            elif partij.uitslag is Uitslag.ZWART_WINT:
                wit_score, zwart_score = Fraction(0), Fraction(1)
            else:
                wit_score = zwart_score = Fraction(1, 2)

            deelnames = (
                (partij.wit_id, Kleur.WIT, wit_score, zwart_waarde),
                (partij.zwart_id, Kleur.ZWART, zwart_score, wit_waarde),
            )
            for speler_id, kleur, eigen_score, waarde_tegenstander in deelnames:
                gespeeld[speler_id] += 1
                bordpunten[speler_id] += eigen_score
                if eigen_score == 1:
                    gewonnen[speler_id] += 1
                    punten[speler_id] += waarde_tegenstander
                elif eigen_score == Fraction(1, 2):
                    remise[speler_id] += 1
                    punten[speler_id] += waarde_tegenstander * config.remise_fractie
                else:
                    verloren[speler_id] += 1
                kleur_geschiedenis[speler_id].append((ronde.nummer, kleur))

            resultaten_tegen[partij.wit_id].append((partij.zwart_id, wit_score))
            resultaten_tegen[partij.zwart_id].append((partij.wit_id, zwart_score))

        for solo in ronde.solo:
            eigen_waarde = waarde_van(solo.speler_id, ronde.nummer)
            fractie = config.fractie_voor_solo(solo.type)
            punten[solo.speler_id] += eigen_waarde * fractie
            tellingen = solo_tellingen[solo.speler_id]
            tellingen[solo.type] = tellingen.get(solo.type, 0) + 1
            if solo.type == SoloType.AFGEMELD:
                afgezegd[solo.speler_id] += 1

    basis = bordpunten if config.sonneborn_berger_basis == "bordpunten" else punten
    sonneborn_berger: dict[str, Fraction] = {}
    for speler_id in ids:
        bijdragen = (
            eigen_score * basis[tegenstander_id]
            for tegenstander_id, eigen_score in resultaten_tegen[speler_id]
        )
        sonneborn_berger[speler_id] = sum(bijdragen, start=Fraction(0))

    laatste_kleur: dict[str, Kleur | None] = {}
    kleurbalans: dict[str, int] = {}
    for speler_id in ids:
        geschiedenis = sorted(kleur_geschiedenis[speler_id], key=lambda t: t[0])
        laatste_kleur[speler_id] = geschiedenis[-1][1] if geschiedenis else None
        wit_aantal = sum(1 for _, kleur in geschiedenis if kleur is Kleur.WIT)
        zwart_aantal = sum(1 for _, kleur in geschiedenis if kleur is Kleur.ZWART)
        kleurbalans[speler_id] = wit_aantal - zwart_aantal

    return {
        p.id: SpelerTotalen(
            id=p.id,
            naam=p.naam,
            waardecijfer=weergave_waarden[p.id],
            punten=punten[p.id],
            bordpunten=bordpunten[p.id],
            sonneborn_berger=sonneborn_berger[p.id],
            gespeeld=gespeeld[p.id],
            gewonnen=gewonnen[p.id],
            remise=remise[p.id],
            verloren=verloren[p.id],
            afgezegd=afgezegd[p.id],
            solo_tellingen=solo_tellingen[p.id],
            laatste_kleur=laatste_kleur[p.id],
            kleurbalans=kleurbalans[p.id],
        )
        for p in spelers
    }
