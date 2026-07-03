from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

import pytest

from keizersysteem.config import KeizerConfig
from keizersysteem.model import Competitie, Partij, Ronde, SoloType, SoloUitslag, Uitslag
from keizersysteem.storage import bewaar, laad


def test_round_trip_zonder_informatieverlies(tmp_path: Path) -> None:
    config = KeizerConfig(
        extra_afwezigheidscodes={"Zk": Fraction(1, 3)},
        volledige_herwaardering_vanaf_ronde=3,
        max_iteraties=10,
    )
    competitie = Competitie(naam="Clubcompetitie", config=config)
    competitie = (
        competitie.met_speler("Jan Jansen", seed=1800)
        .met_speler("Piet Pietersen")
        .met_speler("Kees Klaassen")
    )
    ids = {p.naam: p.id for p in competitie.spelers}
    ronde = Ronde(
        nummer=1,
        partijen=(Partij(ids["Jan Jansen"], ids["Piet Pietersen"], Uitslag.WIT_WINT),),
        solo=(SoloUitslag(ids["Kees Klaassen"], SoloType.EXTERN),),
    )
    competitie = competitie.met_ronde(ronde)

    pad = tmp_path / "competitie.json"
    bewaar(competitie, pad)
    herladen = laad(pad)

    assert herladen == competitie


def test_onbekende_schemaversie_wordt_geweigerd(tmp_path: Path) -> None:
    pad = tmp_path / "oud.json"
    pad.write_text(json.dumps({"schema_versie": 999}), encoding="utf-8")

    with pytest.raises(ValueError, match="schemaversie"):
        laad(pad)
