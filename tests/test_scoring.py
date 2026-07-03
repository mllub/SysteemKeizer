"""Losstaande tests per puntenregel.

Deze roepen bewust de interne `_bereken_totalen` aan in plaats van `bereken_stand`:
dat is de enkelvoudige berekeningsstap die de fixed-point-lus telkens herhaalt, en
isoleert de regels van de iteratieve zoektocht naar een vast punt (die zijn eigen
convergentietests heeft in test_convergence.py).
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

import pytest

from keizersysteem.config import KeizerConfig
from keizersysteem.model import Partij, Player, Ronde, SoloType, SoloUitslag, Uitslag
from keizersysteem.scoring import SpelerTotalen, _bereken_totalen


def _totalen(
    spelers: Sequence[Player],
    rondes: Sequence[Ronde],
    waarden: dict[str, int],
    config: KeizerConfig | None = None,
) -> dict[str, SpelerTotalen]:
    config = config or KeizerConfig()

    def waarde_van(speler_id: str, _ronde_nummer: int) -> int:
        return waarden[speler_id]

    return _bereken_totalen(spelers, rondes, waarde_van, waarden, config)


def test_winst_krijgt_waardecijfer_van_tegenstander() -> None:
    a, b = Player(id="a", naam="A"), Player(id="b", naam="B")
    ronde = Ronde(nummer=1, partijen=(Partij("a", "b", Uitslag.WIT_WINT),))
    totalen = _totalen([a, b], [ronde], {"a": 40, "b": 30})

    assert totalen["a"].punten == 30
    assert totalen["b"].punten == 0
    assert totalen["a"].gewonnen == 1
    assert totalen["b"].verloren == 1
    assert totalen["a"].gespeeld == totalen["b"].gespeeld == 1


def test_remise_krijgt_de_helft_van_het_waardecijfer_van_de_tegenstander() -> None:
    a, b = Player(id="a", naam="A"), Player(id="b", naam="B")
    ronde = Ronde(nummer=1, partijen=(Partij("a", "b", Uitslag.REMISE),))
    totalen = _totalen([a, b], [ronde], {"a": 40, "b": 30})

    assert totalen["a"].punten == Fraction(15)  # helft van b's 30
    assert totalen["b"].punten == Fraction(20)  # helft van a's 40
    assert totalen["a"].remise == totalen["b"].remise == 1


def test_verlies_levert_niets_op_maar_telt_wel_als_gespeeld() -> None:
    a, b = Player(id="a", naam="A"), Player(id="b", naam="B")
    ronde = Ronde(nummer=1, partijen=(Partij("a", "b", Uitslag.ZWART_WINT),))
    totalen = _totalen([a, b], [ronde], {"a": 40, "b": 30})

    assert totalen["a"].punten == 0
    assert totalen["a"].verloren == 1
    assert totalen["a"].gespeeld == 1
    assert totalen["b"].punten == 40
    assert totalen["b"].gewonnen == 1


def test_bye_levert_twee_derde_van_het_eigen_waardecijfer_en_telt_niet_als_gespeeld() -> None:
    a = Player(id="a", naam="A")
    ronde = Ronde(nummer=1, solo=(SoloUitslag("a", SoloType.VRIJ),))
    totalen = _totalen([a], [ronde], {"a": 30})

    assert totalen["a"].punten == Fraction(20)
    assert totalen["a"].gespeeld == 0


def test_afgemeld_levert_een_derde_van_het_eigen_waardecijfer_op() -> None:
    a = Player(id="a", naam="A")
    ronde = Ronde(nummer=1, solo=(SoloUitslag("a", SoloType.AFGEMELD),))
    totalen = _totalen([a], [ronde], {"a": 30})

    assert totalen["a"].punten == Fraction(10)
    assert totalen["a"].afgezegd == 1


def test_afwezig_zonder_bericht_levert_niets_op() -> None:
    a = Player(id="a", naam="A")
    ronde = Ronde(nummer=1, solo=(SoloUitslag("a", SoloType.AFWEZIG),))
    totalen = _totalen([a], [ronde], {"a": 30})

    assert totalen["a"].punten == 0


def test_externe_bondspartij_levert_het_eigen_waardecijfer_op() -> None:
    a = Player(id="a", naam="A")
    ronde = Ronde(nummer=1, solo=(SoloUitslag("a", SoloType.EXTERN),))
    totalen = _totalen([a], [ronde], {"a": 30})

    assert totalen["a"].punten == 30


def test_clubspecifieke_afwezigheidscode_gebruikt_de_geconfigureerde_fractie() -> None:
    config = KeizerConfig(extra_afwezigheidscodes={"Zk": Fraction(1, 3)})
    a = Player(id="a", naam="A")
    ronde = Ronde(nummer=1, solo=(SoloUitslag("a", "Zk"),))
    totalen = _totalen([a], [ronde], {"a": 30}, config=config)

    assert totalen["a"].punten == Fraction(10)


def test_onbekende_solo_code_geeft_een_duidelijke_fout() -> None:
    a = Player(id="a", naam="A")
    ronde = Ronde(nummer=1, solo=(SoloUitslag("a", "onzin"),))
    with pytest.raises(KeyError):
        _totalen([a], [ronde], {"a": 30})


@pytest.mark.parametrize(
    ("rang", "verwacht"),
    [(1, 40), (5, 36), (17, 24), (20, 24)],  # rang 20 clamp't op de minimumwaarde
)
def test_waardecijferschaal_met_clamp_op_minimumwaarde(rang: int, verwacht: int) -> None:
    config = KeizerConfig(startwaarde=40, stap=1, minimumwaarde=24)
    assert config.waardecijfer_op_rang(rang) == verwacht
