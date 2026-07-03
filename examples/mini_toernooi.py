"""Speelt in één keer een compleet mini-toernooi door en drukt de ranglijst af.

Voer uit met: python examples/mini_toernooi.py

Laat de hele keten zien: spelers toevoegen, twee rondes met vaste uitslagen
vastleggen, daarna de indeling van een derde ronde laten voorstellen door de
pairing-module op basis van de tussenstand, die ronde uitspelen en de einduitslag
tonen zoals de CLI 'm ook zou printen.
"""

from __future__ import annotations

from keizersysteem.model import Competitie, Partij, Ronde, Uitslag
from keizersysteem.pairing import maak_indeling
from keizersysteem.scoring import bereken_stand
from keizersysteem.standings import als_tekst, bouw_tabel

NAMEN = ["Aad de Boer", "Bram Visser", "Cor Willems", "Daan Smit", "Eef Bakker", "Frank Mulder"]


def _speler_id(competitie: Competitie, naam: str) -> str:
    return next(p.id for p in competitie.spelers if p.naam == naam)


def main() -> None:
    competitie = Competitie(naam="Voorbeeldcompetitie")
    for naam in NAMEN:
        competitie = competitie.met_speler(naam)
    ids = {naam: _speler_id(competitie, naam) for naam in NAMEN}

    # Ronde 1: nog geen geschiedenis, dus het klassieke Keizer-patroon 1-2, 3-4, 5-6.
    ronde1 = Ronde(
        nummer=1,
        partijen=(
            Partij(ids["Aad de Boer"], ids["Bram Visser"], Uitslag.WIT_WINT),
            Partij(ids["Cor Willems"], ids["Daan Smit"], Uitslag.REMISE),
            Partij(ids["Eef Bakker"], ids["Frank Mulder"], Uitslag.ZWART_WINT),
        ),
    )
    competitie = competitie.met_ronde(ronde1)

    ronde2 = Ronde(
        nummer=2,
        partijen=(
            Partij(ids["Aad de Boer"], ids["Cor Willems"], Uitslag.REMISE),
            Partij(ids["Frank Mulder"], ids["Bram Visser"], Uitslag.WIT_WINT),
            Partij(ids["Daan Smit"], ids["Eef Bakker"], Uitslag.ZWART_WINT),
        ),
    )
    competitie = competitie.met_ronde(ronde2)

    # Ronde 3 laten we door de indelingsmodule zelf voorstellen, op basis van de
    # tussenstand -- zo speelt dit voorbeeld ook de samenwerking tussen scoring en
    # pairing na, precies zoals `keizer indelen` dat zou doen.
    tussenstand = bereken_stand(competitie.spelers, competitie.rondes, competitie.config)
    rangorde = [s.id for s in tussenstand.spelers]
    eerdere_partijen = {
        frozenset({p.wit_id, p.zwart_id}) for r in competitie.rondes for p in r.partijen
    }
    kleurbalans = {s.id: s.kleurbalans for s in tussenstand.spelers}
    laatste_kleur = {s.id: s.laatste_kleur for s in tussenstand.spelers}
    indeling = maak_indeling(rangorde, eerdere_partijen, set(), kleurbalans, laatste_kleur)

    print("Voorgestelde indeling ronde 3 (op basis van de stand na ronde 2):")
    for partij in indeling.partijen:
        wit = competitie.speler(partij.wit_id).naam
        zwart = competitie.speler(partij.zwart_id).naam
        print(f"  {wit} (wit) - {zwart} (zwart)")
    print()

    # Vaste (niet-aselecte) uitslagen zodat dit voorbeeld altijd dezelfde tabel oplevert.
    vaste_uitslagen = [Uitslag.WIT_WINT, Uitslag.REMISE, Uitslag.ZWART_WINT]
    partijen_ronde3 = tuple(
        Partij(partij.wit_id, partij.zwart_id, vaste_uitslagen[i % len(vaste_uitslagen)])
        for i, partij in enumerate(indeling.partijen)
    )
    competitie = competitie.met_ronde(Ronde(nummer=3, partijen=partijen_ronde3))

    stand = bereken_stand(competitie.spelers, competitie.rondes, competitie.config)
    tabel = bouw_tabel(stand, competitie.config)

    print(f"Eindstand na {len(competitie.rondes)} rondes ({stand.iteraties} iteraties nodig):")
    print(als_tekst(tabel, competitie.config))


if __name__ == "__main__":
    main()
