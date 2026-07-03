"""Bewaart en laadt een Competitie als JSON.

Een `schema_versie`-veld vooraan laat toekomstige formaatwijzigingen expliciet
detecteren in plaats van dat een oud bestand stilzwijgend verkeerd wordt ingelezen.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from keizersysteem.config import KeizerConfig
from keizersysteem.model import Competitie, Partij, Player, Ronde, SoloUitslag, Uitslag

SCHEMA_VERSIE = 1


def naar_json(competitie: Competitie) -> dict[str, Any]:
    return {
        "schema_versie": SCHEMA_VERSIE,
        "naam": competitie.naam,
        "spelers": [{"id": p.id, "naam": p.naam, "seed": p.seed} for p in competitie.spelers],
        "rondes": [_ronde_naar_json(r) for r in competitie.rondes],
        "config": competitie.config.naar_json(),
    }


def _ronde_naar_json(ronde: Ronde) -> dict[str, Any]:
    return {
        "nummer": ronde.nummer,
        "partijen": [
            {"wit_id": p.wit_id, "zwart_id": p.zwart_id, "uitslag": p.uitslag.value}
            for p in ronde.partijen
        ],
        "solo": [{"speler_id": s.speler_id, "type": s.type} for s in ronde.solo],
    }


def van_json(data: dict[str, Any]) -> Competitie:
    versie = data.get("schema_versie")
    if versie != SCHEMA_VERSIE:
        raise ValueError(f"onbekende schemaversie: {versie!r} (verwacht {SCHEMA_VERSIE})")

    spelers = tuple(
        Player(id=s["id"], naam=s["naam"], seed=s.get("seed")) for s in data["spelers"]
    )
    rondes = tuple(_ronde_van_json(r) for r in data["rondes"])
    config = KeizerConfig.van_json(data["config"])
    return Competitie(naam=data["naam"], spelers=spelers, rondes=rondes, config=config)


def _ronde_van_json(data: dict[str, Any]) -> Ronde:
    partijen = tuple(
        Partij(wit_id=p["wit_id"], zwart_id=p["zwart_id"], uitslag=Uitslag(p["uitslag"]))
        for p in data["partijen"]
    )
    solo = tuple(SoloUitslag(speler_id=s["speler_id"], type=s["type"]) for s in data["solo"])
    return Ronde(nummer=data["nummer"], partijen=partijen, solo=solo)


def bewaar(competitie: Competitie, pad: Path | str) -> None:
    inhoud = json.dumps(naar_json(competitie), indent=2, ensure_ascii=False)
    Path(pad).write_text(inhoud, encoding="utf-8")


def laad(pad: Path | str) -> Competitie:
    data = json.loads(Path(pad).read_text(encoding="utf-8"))
    return van_json(data)
