# CLI-naslag

Alle commando's werken op één JSON-bestand dat de hele competitie bevat: elk commando
leest het in, past er iets op toe en schrijft het terug. Zet `PYTHONUTF8=1` voor correcte
weergave van accenten op oudere Windows-consoles.

## `keizer nieuw <bestand> <naam>`

Maakt een nieuwe, lege competitie aan. Faalt als het bestand al bestaat.

```bash
keizer nieuw competitie.json "Clubcompetitie 2026"
```

## `keizer speler toevoegen <bestand> <naam> [--seed N]`

Voegt een speler toe. `--seed` is optioneel (bv. Elo) en bepaalt alleen de
begin-volgorde vóór er iets gespeeld is (ronde-1-indeling + eerste waardecijfer).

```bash
keizer speler toevoegen competitie.json "Jan Jansen" --seed 1800
keizer speler toevoegen competitie.json "Piet Pietersen"
```

## `keizer indelen <bestand> [--afwezig NAAM ...]`

Berekent de actuele stand en stelt de indeling van de eerstvolgende ronde voor
(dichtstbijzijnde op de ranglijst, geen herhaalde paringen waar te vermijden,
kleurbalans). Herhaal `--afwezig` per afwezige speler. Legt niets vast -- dat doe je met
`uitslag`/`afwezigheid`.

```bash
keizer indelen competitie.json
keizer indelen competitie.json --afwezig "Piet Pietersen" --afwezig kees-klaassen
```

## `keizer uitslag <bestand> <ronde> <wit> <zwart> <resultaat>`

Legt één partijuitslag vast. `<resultaat>` is `wit`, `remise` of `zwart`. Spelers mogen
bij naam of id opgegeven worden; bij een dubbelzinnige naam vraagt de CLI om de id.

```bash
keizer uitslag competitie.json 1 "Jan Jansen" "Piet Pietersen" wit
keizer uitslag competitie.json 1 "Klaas Klaassen" "Marie de Vries" remise
```

## `keizer afwezigheid <bestand> <ronde> <speler> <type>`

Legt een niet-gepaarde uitslag vast. `<type>` is `vrij` (bye), `afgemeld`, `afwezig`,
`extern`, of een clubspecifieke code uit `KeizerConfig.extra_afwezigheidscodes`
(bv. `Zk` voor ziek, als die in de config is toegevoegd).

```bash
keizer afwezigheid competitie.json 1 "Marie de Vries" vrij
keizer afwezigheid competitie.json 2 "Jan Jansen" afgemeld
```

## `keizer stand <bestand> [--csv]`

Toont de actuele ranglijst (herberekend tot een vast punt). Met `--csv` komt dezelfde
tabel als CSV op stdout -- omleiden naar een bestand met `>`.

```bash
keizer stand competitie.json
keizer stand competitie.json --csv > ronde1.csv
```

Als de herberekening geen vast punt vindt (te weinig onderscheidende resultaten, zie
README), meldt dit commando dat duidelijk in plaats van een tabel te tonen.
