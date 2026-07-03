from __future__ import annotations

from fractions import Fraction

from keizersysteem.config import KeizerConfig
from keizersysteem.model import Kleur
from keizersysteem.scoring import SpelerTotalen, StandResultaat
from keizersysteem.standings import als_csv, als_tekst, bouw_tabel


def _speler(**overrides: object) -> SpelerTotalen:
    basis: dict[str, object] = {
        "id": "x",
        "naam": "X",
        "waardecijfer": 40,
        "punten": Fraction(0),
        "bordpunten": Fraction(0),
        "sonneborn_berger": Fraction(0),
        "gespeeld": 0,
        "gewonnen": 0,
        "remise": 0,
        "verloren": 0,
        "afgezegd": 0,
        "solo_tellingen": {},
        "laatste_kleur": None,
        "kleurbalans": 0,
    }
    basis.update(overrides)
    return SpelerTotalen(**basis)  # type: ignore[arg-type]


def test_percentage_is_gebaseerd_op_bordpunten_niet_op_keizerpunten() -> None:
    speler = _speler(punten=Fraction(999), bordpunten=Fraction(1), gespeeld=2)
    stand = StandResultaat(spelers=(speler,), iteraties=1)
    tabel = bouw_tabel(stand, KeizerConfig())
    assert tabel[0].perc == Fraction(50)


def test_geen_partijen_geeft_percentage_nul_geen_deling_door_nul() -> None:
    speler = _speler(gespeeld=0)
    stand = StandResultaat(spelers=(speler,), iteraties=1)
    tabel = bouw_tabel(stand, KeizerConfig())
    assert tabel[0].perc == 0


def test_kleur_en_balans_codes() -> None:
    speler = _speler(laatste_kleur=Kleur.ZWART, kleurbalans=-2)
    stand = StandResultaat(spelers=(speler,), iteraties=1)
    tabel = bouw_tabel(stand, KeizerConfig())
    assert tabel[0].kl == "Z"
    assert tabel[0].al == "-2"


def test_geen_partij_gespeeld_geeft_streepje_als_kleurcode() -> None:
    speler = _speler(laatste_kleur=None)
    stand = StandResultaat(spelers=(speler,), iteraties=1)
    tabel = bouw_tabel(stand, KeizerConfig())
    assert tabel[0].kl == "-"


def test_extra_afwezigheidskolommen_komen_alleen_uit_de_config() -> None:
    config = KeizerConfig(extra_afwezigheidscodes={"Zk": Fraction(1, 3)})
    speler = _speler(solo_tellingen={"Zk": 2, "vrij": 1})
    stand = StandResultaat(spelers=(speler,), iteraties=1)
    tabel = bouw_tabel(stand, config)
    assert tabel[0].extra == {"Zk": 2}


def test_tekst_en_csv_bevatten_alle_verwachte_kolomkoppen() -> None:
    speler = _speler()
    stand = StandResultaat(spelers=(speler,), iteraties=1)
    config = KeizerConfig(extra_afwezigheidscodes={"Zk": Fraction(1, 3)})
    tabel = bouw_tabel(stand, config)

    tekst = als_tekst(tabel, config)
    csv_tekst = als_csv(tabel, config)

    verwachte_koppen = (
        "Nr", "Naam", "Punten", "Wa", "Gsp", "Gw", "Rm", "Vl",
        "Af", "Perc", "WP", "SB", "Kl", "Al", "Zk",
    )
    for kop in verwachte_koppen:
        assert kop in tekst
        assert kop in csv_tekst
