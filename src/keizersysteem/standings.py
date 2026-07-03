"""Zet een `StandResultaat` om in de ranglijsttabel die clubs gewend zijn: vaste
kolommen (Nr t/m Al) plus de eventuele extra afwezigheidskolommen uit de config."""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from keizersysteem.config import KeizerConfig
from keizersysteem.model import Kleur
from keizersysteem.scoring import StandResultaat

_KOLOMMEN = (
    "Nr",
    "Naam",
    "Punten",
    "Wa",
    "Gsp",
    "Gw",
    "Rm",
    "Vl",
    "Af",
    "Perc",
    "WP",
    "SB",
    "Kl",
    "Al",
)


@dataclass(frozen=True, slots=True)
class StandRij:
    nr: int
    naam: str
    punten: Fraction
    wa: int
    gsp: int
    gw: int
    rm: int
    vl: int
    af: int
    perc: Fraction
    wp: Fraction
    sb: Fraction
    kl: str
    al: str
    extra: dict[str, int]


def bouw_tabel(stand: StandResultaat, config: KeizerConfig) -> list[StandRij]:
    extra_codes = list(config.extra_afwezigheidscodes)
    rijen = []
    for nr, speler in enumerate(stand.spelers, start=1):
        perc = (speler.bordpunten / speler.gespeeld * 100) if speler.gespeeld else Fraction(0)
        rijen.append(
            StandRij(
                nr=nr,
                naam=speler.naam,
                punten=speler.punten,
                wa=speler.waardecijfer,
                gsp=speler.gespeeld,
                gw=speler.gewonnen,
                rm=speler.remise,
                vl=speler.verloren,
                af=speler.afgezegd,
                perc=perc,
                wp=speler.bordpunten,
                sb=speler.sonneborn_berger,
                kl=_kleur_code(speler.laatste_kleur),
                al=_balans_code(speler.kleurbalans),
                extra={code: speler.solo_tellingen.get(code, 0) for code in extra_codes},
            )
        )
    return rijen


def _kleur_code(kleur: Kleur | None) -> str:
    if kleur is Kleur.WIT:
        return "W"
    if kleur is Kleur.ZWART:
        return "Z"
    return "-"  # geen partij gespeeld (alleen vrij/afwezig/afgemeld gehad)


def _balans_code(balans: int) -> str:
    return "0" if balans == 0 else f"{balans:+d}"


def _fmt_getal(f: Fraction) -> str:
    """Puur ASCII-decimaal, bewust geen ½-achtige glyphs: die renderen niet betrouwbaar
    op elke Windows-codepagina/terminal-combinatie waar dit systeem op draait."""
    if f.denominator == 1:
        return str(f.numerator)
    return f"{float(f):.2f}".rstrip("0").rstrip(".")


def _fmt_bord(f: Fraction) -> str:
    return _fmt_getal(f)


def _rij_naar_tekst(rij: StandRij, extra_codes: Sequence[str]) -> list[str]:
    basis = [
        str(rij.nr),
        rij.naam,
        _fmt_getal(rij.punten),
        str(rij.wa),
        str(rij.gsp),
        str(rij.gw),
        str(rij.rm),
        str(rij.vl),
        str(rij.af),
        f"{_fmt_getal(rij.perc)}%",
        _fmt_bord(rij.wp),
        _fmt_getal(rij.sb),
        rij.kl,
        rij.al,
    ]
    basis += [str(rij.extra.get(code, 0)) for code in extra_codes]
    return basis


def als_tekst(rijen: Sequence[StandRij], config: KeizerConfig) -> str:
    extra_codes = list(config.extra_afwezigheidscodes)
    kop = [*_KOLOMMEN, *extra_codes]
    alle_rijen = [kop, *(_rij_naar_tekst(rij, extra_codes) for rij in rijen)]
    breedtes = [max(len(rij[i]) for rij in alle_rijen) for i in range(len(kop))]

    def opmaken(rij: Sequence[str]) -> str:
        delen = [
            waarde.ljust(breedte) if i == 1 else waarde.rjust(breedte)
            for i, (waarde, breedte) in enumerate(zip(rij, breedtes, strict=True))
        ]
        return "  ".join(delen)

    regels = [opmaken(kop), "  ".join("-" * b for b in breedtes)]
    regels += [opmaken(rij) for rij in alle_rijen[1:]]
    return "\n".join(regels)


def als_csv(rijen: Sequence[StandRij], config: KeizerConfig) -> str:
    extra_codes = list(config.extra_afwezigheidscodes)
    buffer = io.StringIO()
    schrijver = csv.writer(buffer)
    schrijver.writerow([*_KOLOMMEN, *extra_codes])
    for rij in rijen:
        schrijver.writerow(_rij_naar_tekst(rij, extra_codes))
    return buffer.getvalue()
