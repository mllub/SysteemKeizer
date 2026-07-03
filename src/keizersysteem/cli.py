"""Command-line interface voor het beheren van een Keizercompetitie.

Elke subopdracht leest het competitiebestand in, past er iets op toe en schrijft het
weer weg -- er draait geen server, de staat leeft gewoon in het JSON-bestand.
"""

from __future__ import annotations

from pathlib import Path

import typer

from keizersysteem.model import Competitie, Partij, Ronde, SoloUitslag, Uitslag
from keizersysteem.pairing import maak_indeling
from keizersysteem.scoring import NietGeconvergeerd, StandResultaat, bereken_stand
from keizersysteem.standings import als_csv, als_tekst, bouw_tabel
from keizersysteem.storage import bewaar, laad

app = typer.Typer(help="Beheer van een interne competitie volgens het Keizersysteem.")
speler_app = typer.Typer(help="Spelers toevoegen en opzoeken.")
app.add_typer(speler_app, name="speler")

_UITSLAGEN = {"wit": Uitslag.WIT_WINT, "remise": Uitslag.REMISE, "zwart": Uitslag.ZWART_WINT}


def _open_competitie(bestand: Path) -> Competitie:
    if not bestand.exists():
        raise typer.BadParameter(f"bestand niet gevonden: {bestand}")
    return laad(bestand)


def _vind_speler_id(competitie: Competitie, tekst: str) -> str:
    for p in competitie.spelers:
        if p.id == tekst:
            return p.id
    treffers = [p for p in competitie.spelers if p.naam.lower() == tekst.lower()]
    if len(treffers) == 1:
        return treffers[0].id
    if not treffers:
        raise typer.BadParameter(f"onbekende speler: {tekst!r}")
    raise typer.BadParameter(f"naam {tekst!r} is niet eenduidig, gebruik de speler-id")


def _ronde_ophalen(competitie: Competitie, nummer: int) -> Ronde:
    for r in competitie.rondes:
        if r.nummer == nummer:
            return r
    return Ronde(nummer=nummer)


def _bereken_stand_of_stop(competitie: Competitie) -> StandResultaat:
    try:
        return bereken_stand(competitie.spelers, competitie.rondes, competitie.config)
    except NietGeconvergeerd as fout:
        typer.echo(
            "de herberekening vindt geen stabiele ranglijst (nog te weinig onderscheidende "
            f"resultaten om de gelijke stand te doorbreken): {fout}",
            err=True,
        )
        raise typer.Exit(code=1) from fout


@app.command()
def nieuw(bestand: Path, naam: str) -> None:
    """Maak een nieuwe, lege competitie aan."""
    if bestand.exists():
        raise typer.BadParameter(f"bestand bestaat al: {bestand}")
    bewaar(Competitie(naam=naam), bestand)
    typer.echo(f"competitie {naam!r} aangemaakt in {bestand}")


@speler_app.command("toevoegen")
def speler_toevoegen(bestand: Path, naam: str, seed: int = typer.Option(None)) -> None:
    """Voeg een speler toe aan de competitie."""
    competitie = _open_competitie(bestand)
    competitie = competitie.met_speler(naam, seed=seed)
    bewaar(competitie, bestand)
    typer.echo(f"speler {naam!r} toegevoegd")


@app.command()
def indelen(
    bestand: Path, afwezig: list[str] = typer.Option([], "--afwezig", help="naam of id")
) -> None:
    """Genereer een voorstel voor de indeling van de volgende ronde."""
    competitie = _open_competitie(bestand)
    stand = _bereken_stand_of_stop(competitie)
    rangorde = [s.id for s in stand.spelers]

    eerdere_partijen = {
        frozenset({p.wit_id, p.zwart_id}) for r in competitie.rondes for p in r.partijen
    }
    kleurbalans = {s.id: s.kleurbalans for s in stand.spelers}
    laatste_kleur = {s.id: s.laatste_kleur for s in stand.spelers}
    afwezig_ids = {_vind_speler_id(competitie, naam) for naam in afwezig}

    indeling = maak_indeling(rangorde, eerdere_partijen, afwezig_ids, kleurbalans, laatste_kleur)
    volgende_ronde = len(competitie.rondes) + 1

    typer.echo(f"indeling ronde {volgende_ronde}:")
    for partij in indeling.partijen:
        wit = competitie.speler(partij.wit_id).naam
        zwart = competitie.speler(partij.zwart_id).naam
        typer.echo(f"  {wit} (wit) - {zwart} (zwart)")
    if indeling.bye is not None:
        typer.echo(f"  vrij: {competitie.speler(indeling.bye).naam}")
    if indeling.moest_herhalen:
        typer.echo("  let op: kon niet overal herhaling vermijden")


@app.command()
def uitslag(bestand: Path, ronde: int, wit: str, zwart: str, resultaat: str) -> None:
    """Leg de uitslag van één partij vast (resultaat: wit, remise of zwart)."""
    if resultaat not in _UITSLAGEN:
        raise typer.BadParameter("resultaat moet 'wit', 'remise' of 'zwart' zijn")

    competitie = _open_competitie(bestand)
    wit_id = _vind_speler_id(competitie, wit)
    zwart_id = _vind_speler_id(competitie, zwart)

    bestaande = _ronde_ophalen(competitie, ronde)
    nieuwe_partij = Partij(wit_id=wit_id, zwart_id=zwart_id, uitslag=_UITSLAGEN[resultaat])
    bijgewerkt = Ronde(
        nummer=ronde, partijen=(*bestaande.partijen, nieuwe_partij), solo=bestaande.solo
    )
    competitie = competitie.met_ronde(bijgewerkt)
    bewaar(competitie, bestand)
    typer.echo(f"ronde {ronde}: {wit} - {zwart}, {resultaat}")


@app.command()
def afwezigheid(bestand: Path, ronde: int, speler_naam: str, type_code: str) -> None:
    """Leg een niet-gepaarde uitslag vast: vrij, afgemeld, afwezig, extern of een
    clubspecifieke code uit de config (bv. Zk voor ziek)."""
    competitie = _open_competitie(bestand)
    speler_id = _vind_speler_id(competitie, speler_naam)
    try:
        competitie.config.fractie_voor_solo(type_code)
    except KeyError as fout:
        raise typer.BadParameter(str(fout)) from fout

    bestaande = _ronde_ophalen(competitie, ronde)
    nieuwe_solo = SoloUitslag(speler_id=speler_id, type=type_code)
    bijgewerkt = Ronde(
        nummer=ronde, partijen=bestaande.partijen, solo=(*bestaande.solo, nieuwe_solo)
    )
    competitie = competitie.met_ronde(bijgewerkt)
    bewaar(competitie, bestand)
    typer.echo(f"ronde {ronde}: {type_code} vastgelegd voor {speler_naam}")


@app.command()
def stand(bestand: Path, csv: bool = False) -> None:
    """Toon (of exporteer met --csv) de actuele ranglijst."""
    competitie = _open_competitie(bestand)
    resultaat = _bereken_stand_of_stop(competitie)
    tabel = bouw_tabel(resultaat, competitie.config)
    typer.echo(als_csv(tabel, competitie.config) if csv else als_tekst(tabel, competitie.config))


if __name__ == "__main__":
    app()
