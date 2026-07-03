"""Tests voor de fixed-point-herberekening zelf: een geval dat pas na een paar
iteraties stabiliseert, en een geval dat wiskundig gewoon geen vast punt heeft."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

import pytest

from keizersysteem.model import Competitie, Partij, Ronde, Uitslag
from keizersysteem.scoring import NietGeconvergeerd, bereken_stand


def _competitie(namen: Sequence[str]) -> Competitie:
    competitie = Competitie(naam="test")
    for naam in namen:
        competitie = competitie.met_speler(naam)
    return competitie


def test_ranglijst_verschuift_over_meerdere_iteraties_voor_het_vaste_punt() -> None:
    c = _competitie(["Aad", "Bram", "Cor", "Daan", "Eef", "Frank"])
    ids = {p.naam: p.id for p in c.spelers}

    r1 = Ronde(
        nummer=1,
        partijen=(
            Partij(ids["Aad"], ids["Frank"], Uitslag.ZWART_WINT),
            Partij(ids["Bram"], ids["Eef"], Uitslag.REMISE),
            Partij(ids["Cor"], ids["Daan"], Uitslag.REMISE),
        ),
    )
    c = c.met_ronde(r1)
    r2 = Ronde(
        nummer=2,
        partijen=(
            Partij(ids["Aad"], ids["Bram"], Uitslag.REMISE),
            Partij(ids["Cor"], ids["Eef"], Uitslag.WIT_WINT),
            Partij(ids["Daan"], ids["Frank"], Uitslag.ZWART_WINT),
        ),
    )
    c = c.met_ronde(r2)

    stand = bereken_stand(c.spelers, c.rondes, c.config)

    # Dit scenario is bewust zo gekozen dat de rangorde na de eerste gok nog minstens
    # één keer omslaat voordat hij stabiliseert -- geen toevalstreffer op 2 iteraties.
    assert stand.iteraties >= 3
    punten_per_naam = {s.naam: s.punten for s in stand.spelers}
    volgorde = [s.naam for s in stand.spelers]
    assert volgorde == sorted(volgorde, key=lambda naam: punten_per_naam[naam], reverse=True)


def test_symmetrische_remise_zonder_ander_aanknopingspunt_convergeert_niet() -> None:
    """Twee spelers die alleen tegen elkaar remise speelden hebben geen stabiele
    rangorde: wie er momenteel bovenaan staat, geeft de ander (via de remiseregel)
    juist meer punten dan zichzelf krijgt, dus de volgorde blijft eeuwig omslaan. Dat
    is een wiskundig inherente eigenschap van het naïeve Keizersysteem bij te weinig
    onderscheidende informatie -- geen implementatiefout. De engine moet dat melden in
    plaats van een willekeurige uitkomst te presenteren."""
    c = _competitie(["Aad", "Bram"])
    ids = {p.naam: p.id for p in c.spelers}
    ronde = Ronde(nummer=1, partijen=(Partij(ids["Aad"], ids["Bram"], Uitslag.REMISE),))
    c = c.met_ronde(ronde)

    with pytest.raises(NietGeconvergeerd):
        bereken_stand(c.spelers, c.rondes, c.config)


def test_max_iteraties_guard_geeft_ook_een_nette_fout() -> None:
    c = _competitie(["Aad", "Bram"])
    ids = {p.naam: p.id for p in c.spelers}
    ronde = Ronde(nummer=1, partijen=(Partij(ids["Aad"], ids["Bram"], Uitslag.REMISE),))
    c = c.met_ronde(ronde)
    kleine_guard = replace(c.config, max_iteraties=2)

    with pytest.raises(NietGeconvergeerd):
        bereken_stand(c.spelers, c.rondes, kleine_guard)
