"""Indeling van een nieuwe ronde op basis van de actuele ranglijst.

Strategie: verwerk de aanwezige spelers in ranglijstvolgorde. Voor de bovenste
nog-ongekoppelde speler wordt gezocht naar de dichtstbijzijnde nog-ongekoppelde speler
verderop op de lijst waartegen nog niet gespeeld is. Lukt dat ergens verderop niet zonder
in een impasse te lopen, dan backtrackt de zoektocht één stap en probeert de eerstvolgende
kandidaat op die plek -- een kleine, complete backtracking-search dus, geen slimme
heuristiek. Voor de groepsgroottes waar dit systeem voor bedoeld is (een clubcompetitie,
geen duizenden spelers) is dat ruim snel genoeg.

Kan geen enkele indeling zonder herhaling gevonden worden (bv. iedereen heeft al tegen
iedereen gespeeld), dan valt de zoektocht terug op een indeling mét herhaling en meldt dat
expliciet via `Indeling.moest_herhalen`, in plaats van stil te falen.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from keizersysteem.model import Kleur


@dataclass(frozen=True, slots=True)
class VoorgesteldePartij:
    wit_id: str
    zwart_id: str


@dataclass(frozen=True, slots=True)
class Indeling:
    partijen: tuple[VoorgesteldePartij, ...]
    bye: str | None
    moest_herhalen: bool


def maak_indeling(
    rangorde: Sequence[str],
    eerdere_partijen: set[frozenset[str]],
    afwezigen: set[str],
    kleurbalans: dict[str, int],
    laatste_kleur: dict[str, Kleur | None],
) -> Indeling:
    aanwezigen = [speler_id for speler_id in rangorde if speler_id not in afwezigen]

    bye_speler: str | None = None
    if len(aanwezigen) % 2 == 1:
        bye_speler = aanwezigen[-1]
        aanwezigen = aanwezigen[:-1]

    matching = _zoek_matching(aanwezigen, eerdere_partijen)
    moest_herhalen = False
    if matching is None:
        matching = _zoek_matching(aanwezigen, set())
        moest_herhalen = True
    if matching is None:
        raise RuntimeError("kon geen indeling maken voor deze groep, zelfs niet met herhaling")

    partijen = tuple(
        VoorgesteldePartij(*_bepaal_kleuren(a, b, kleurbalans, laatste_kleur)) for a, b in matching
    )
    return Indeling(partijen=partijen, bye=bye_speler, moest_herhalen=moest_herhalen)


def _zoek_matching(
    over: list[str], verboden: set[frozenset[str]]
) -> list[tuple[str, str]] | None:
    if not over:
        return []

    eerste, *rest = over
    for i, kandidaat in enumerate(rest):
        if frozenset({eerste, kandidaat}) in verboden:
            continue
        resterend = rest[:i] + rest[i + 1 :]
        vervolg = _zoek_matching(resterend, verboden)
        if vervolg is not None:
            return [(eerste, kandidaat), *vervolg]
    return None


def _bepaal_kleuren(
    a: str, b: str, kleurbalans: dict[str, int], laatste_kleur: dict[str, Kleur | None]
) -> tuple[str, str]:
    """Retourneert (wit_id, zwart_id). `a` staat hoger op de ranglijst dan `b`."""
    balans_a = kleurbalans.get(a, 0)
    balans_b = kleurbalans.get(b, 0)
    if balans_a > balans_b:
        return b, a  # a had verhoudingsgewijs vaker wit, dus a krijgt nu zwart
    if balans_b > balans_a:
        return a, b

    if laatste_kleur.get(a) is Kleur.WIT:
        return b, a
    if laatste_kleur.get(b) is Kleur.WIT:
        return a, b

    return a, b  # geen aanknopingspunt: de hoogst geplaatste krijgt wit
