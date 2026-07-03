"""Property-based tests (Hypothesis) voor invarianten die voor willekeurige kleine
toernooien moeten opgaan.

Belangrijk: convergentie zelf is GEEN universele garantie (zie test_convergence.py --
sommige combinaties van resultaten hebben wiskundig gewoon geen vast punt). De
invariant hier is daarom zwakker maar eerlijker: de herberekening termineert altijd
netjes, binnen `max_iteraties`, óf met een expliciete `NietGeconvergeerd` -- nooit met
een andere crash en nooit hangend.
"""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from keizersysteem.model import Competitie, Partij, Ronde, SoloType, SoloUitslag, Uitslag
from keizersysteem.pairing import maak_indeling
from keizersysteem.scoring import NietGeconvergeerd, bereken_stand

_NAMEN = st.lists(
    st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=2, max_size=8),
    min_size=2,
    max_size=6,
    unique=True,
)
_UITSLAGEN = list(Uitslag)


@st.composite
def _toernooien(draw: st.DrawFn) -> tuple[list[str], list[list[tuple[int, int, Uitslag]]]]:
    namen = draw(_NAMEN)
    n = len(namen)
    aantal_rondes = draw(st.integers(min_value=1, max_value=3))
    rondedata: list[list[tuple[int, int, Uitslag]]] = []
    for _ in range(aantal_rondes):
        volgorde = draw(st.permutations(list(range(n))))
        partijen: list[tuple[int, int, Uitslag]] = []
        i = 0
        while i + 1 < n:
            uitslag = draw(st.sampled_from(_UITSLAGEN))
            partijen.append((volgorde[i], volgorde[i + 1], uitslag))
            i += 2
        rondedata.append(partijen)
    return namen, rondedata


def _bouw_competitie(
    namen: list[str], rondedata: list[list[tuple[int, int, Uitslag]]]
) -> Competitie:
    competitie = Competitie(naam="property-test")
    for naam in namen:
        competitie = competitie.met_speler(naam)
    ids = [p.id for p in competitie.spelers]

    for nummer, partijen_spec in enumerate(rondedata, start=1):
        partijen = tuple(Partij(ids[a], ids[b], uitslag) for a, b, uitslag in partijen_spec)
        gepaard = {i for a, b, _ in partijen_spec for i in (a, b)}
        vrij = [i for i in range(len(ids)) if i not in gepaard][:1]  # hoogstens één bye
        solo = tuple(SoloUitslag(ids[i], SoloType.VRIJ) for i in vrij)
        competitie = competitie.met_ronde(Ronde(nummer=nummer, partijen=partijen, solo=solo))
    return competitie


@settings(max_examples=50, deadline=None)
@given(_toernooien())
def test_herberekening_termineert_altijd_netjes(
    toernooi: tuple[list[str], list[list[tuple[int, int, Uitslag]]]],
) -> None:
    namen, rondedata = toernooi
    competitie = _bouw_competitie(namen, rondedata)
    try:
        stand = bereken_stand(competitie.spelers, competitie.rondes, competitie.config)
    except NietGeconvergeerd:
        return  # een gedetecteerde, inherente oscillatie is een geldige uitkomst

    assert stand.iteraties <= competitie.config.max_iteraties
    assert {s.id for s in stand.spelers} == {p.id for p in competitie.spelers}


@settings(max_examples=50, deadline=None)
@given(_toernooien())
def test_punten_en_bordpunten_blijven_binnen_geldige_grenzen(
    toernooi: tuple[list[str], list[list[tuple[int, int, Uitslag]]]],
) -> None:
    namen, rondedata = toernooi
    competitie = _bouw_competitie(namen, rondedata)
    try:
        stand = bereken_stand(competitie.spelers, competitie.rondes, competitie.config)
    except NietGeconvergeerd:
        return

    for speler in stand.spelers:
        assert speler.punten >= 0
        assert speler.gespeeld >= 0
        assert 0 <= speler.bordpunten <= speler.gespeeld


@settings(max_examples=50, deadline=None)
@given(_toernooien())
def test_gespeeld_telt_precies_het_aantal_partij_deelnames(
    toernooi: tuple[list[str], list[list[tuple[int, int, Uitslag]]]],
) -> None:
    namen, rondedata = toernooi
    competitie = _bouw_competitie(namen, rondedata)
    try:
        stand = bereken_stand(competitie.spelers, competitie.rondes, competitie.config)
    except NietGeconvergeerd:
        return

    verwacht: dict[str, int] = {p.id: 0 for p in competitie.spelers}
    for ronde in competitie.rondes:
        for partij in ronde.partijen:
            verwacht[partij.wit_id] += 1
            verwacht[partij.zwart_id] += 1

    for speler in stand.spelers:
        assert speler.gespeeld == verwacht[speler.id]


@settings(max_examples=50, deadline=None)
@given(st.integers(min_value=2, max_value=12))
def test_indeling_dekt_iedereen_precies_een_keer_af(n: int) -> None:
    rangorde = [f"s{i}" for i in range(n)]
    indeling = maak_indeling(rangorde, set(), set(), {}, {})

    deelnemers: list[str] = []
    for partij in indeling.partijen:
        assert partij.wit_id != partij.zwart_id
        deelnemers += [partij.wit_id, partij.zwart_id]
    if indeling.bye is not None:
        deelnemers.append(indeling.bye)

    assert sorted(deelnemers) == sorted(rangorde)
    assert indeling.bye is None if n % 2 == 0 else indeling.bye is not None
