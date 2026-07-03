from __future__ import annotations

from keizersysteem.model import Kleur
from keizersysteem.pairing import maak_indeling


def test_ronde_1_bij_volledige_opkomst_koppelt_1_2_3_4() -> None:
    rangorde = ["a", "b", "c", "d"]
    indeling = maak_indeling(rangorde, set(), set(), {}, {})
    paren = {frozenset({p.wit_id, p.zwart_id}) for p in indeling.partijen}
    assert paren == {frozenset({"a", "b"}), frozenset({"c", "d"})}
    assert indeling.bye is None
    assert not indeling.moest_herhalen


def test_vermijdt_een_eerdere_paring_als_dat_kan() -> None:
    rangorde = ["a", "b", "c", "d"]
    eerder = {frozenset({"a", "b"})}
    indeling = maak_indeling(rangorde, eerder, set(), {}, {})
    paren = {frozenset({p.wit_id, p.zwart_id}) for p in indeling.partijen}
    assert frozenset({"a", "b"}) not in paren
    assert not indeling.moest_herhalen


def test_oneven_aantal_geeft_bye_aan_de_laagst_geplaatste_aanwezige() -> None:
    rangorde = ["a", "b", "c", "d", "e"]
    indeling = maak_indeling(rangorde, set(), set(), {}, {})
    assert indeling.bye == "e"
    assert len(indeling.partijen) == 2


def test_afwezigen_doen_niet_mee_en_beinvloeden_de_bye_wel() -> None:
    rangorde = ["a", "b", "c", "d"]
    indeling = maak_indeling(rangorde, set(), afwezigen={"b"}, kleurbalans={}, laatste_kleur={})
    deelnemers = {p.wit_id for p in indeling.partijen} | {p.zwart_id for p in indeling.partijen}
    assert "b" not in deelnemers
    assert indeling.bye == "d"  # laagst geplaatste van de overgebleven aanwezigen (a, c, d)


def test_valt_terug_op_herhaling_als_er_geen_alternatief_is() -> None:
    rangorde = ["a", "b"]
    eerder = {frozenset({"a", "b"})}
    indeling = maak_indeling(rangorde, eerder, set(), {}, {})
    assert indeling.moest_herhalen
    assert len(indeling.partijen) == 1


def test_grootste_kleuronbalans_krijgt_de_ondervertegenwoordigde_kleur() -> None:
    indeling = maak_indeling(["a", "b"], set(), set(), {"a": 2, "b": -2}, {})
    partij = indeling.partijen[0]
    assert partij.zwart_id == "a"  # a had per saldo vaker wit, dus nu zwart
    assert partij.wit_id == "b"


def test_gelijke_balans_valt_terug_op_wie_afgelopen_ronde_wit_had() -> None:
    indeling = maak_indeling(
        ["a", "b"], set(), set(), {"a": 0, "b": 0}, {"a": Kleur.WIT, "b": Kleur.ZWART}
    )
    partij = indeling.partijen[0]
    assert partij.zwart_id == "a"
    assert partij.wit_id == "b"


def test_geen_enkel_aanknopingspunt_geeft_wit_aan_de_hoogst_geplaatste() -> None:
    indeling = maak_indeling(["a", "b"], set(), set(), {}, {})
    partij = indeling.partijen[0]
    assert partij.wit_id == "a"
    assert partij.zwart_id == "b"
