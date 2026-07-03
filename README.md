# Keizersysteem

Een Python-implementatie van het Nederlandse **Systeem Keizer**: de manier waarop veel
schaak- en damclubs hun interne (ladder-achtige) competitie indelen en berekenen. Van
ronde-indeling tot ranglijst, inclusief de beruchte iteratieve herberekening.

Gebouwd als bibliotheek (`src/keizersysteem/`) met een dunne CLI eromheen, zodat de
rekenkern los van opslag en interface getest kan worden.

## Installatie

Met [uv](https://docs.astral.sh/uv/) (leest de dev-dependencies automatisch uit
`[dependency-groups]` in `pyproject.toml`):

```bash
uv sync
uv run pytest
```

Of met gewone `pip` in een virtualenv:

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -e .
pip install pytest hypothesis ruff mypy
```

Vereist Python 3.12 of hoger.

**Windows-tip:** zet `PYTHONUTF8=1` (of draai in Windows Terminal/PowerShell met een
UTF-8-codepagina, `chcp 65001`) voordat je de CLI gebruikt. Zonder dat kunnen Nederlandse
tekens in de hulptekst rommelig renderen in oudere consoles (`cmd.exe` met de
standaard-codepagina) -- puur een terminal-kwestie, geen functioneel probleem. De
ranglijsttabel en CSV-export zelf gebruiken bewust alleen ASCII, precies om dit soort
gedoe daar te vermijden.

## Het algoritme, in eigen woorden

Elke speler krijgt per ronde een **waardecijfer** dat puur van zijn plek op de actuele
ranglijst afhangt: nummer 1 krijgt de hoogste waarde, en elke plek erna levert een vaste
stap minder op, met een bodemwaarde zodra de schaal "op" is (standaard: nr. 1 = 40, stap
1, bodem 24 -- de praktijkwaarden uit een 17-spelerscompetitie).

Punten per partij zijn een functie van het waardecijfer van de **tegenstander**:

| Uitslag                        | Punten                              |
|---------------------------------|--------------------------------------|
| Winst                            | waardecijfer van de tegenstander     |
| Remise                           | de helft daarvan                     |
| Verlies                          | 0 (telt wel als gespeeld)             |
| Vrij/bye (oneven aantal)         | 2/3 van het **eigen** waardecijfer    |
| Afgemeld met kennisgeving        | 1/3 van het eigen waardecijfer        |
| Afwezig zonder bericht           | 0                                     |
| Externe bondspartij              | het eigen waardecijfer                |

Het lastige zit in de **herberekening**: omdat punten afhangen van het *huidige*
waardecijfer van de tegenstander, verschuift de hele ranglijst zodra er een uitslag
bijkomt. De sleutel om dat goed te definiëren: er bestaat op elk moment maar één actuele
waardecijferset (afgeleid van de huidige totaalstand), en die wordt losgelaten op *alle*
rondes tegelijk, ook de oudste. Dat verandert de totalen, dus de rangorde, dus de
volgende waardecijferset -- en dat herhalen we tot de rangorde niet meer beweegt (een
vast punt), met een `max_iteraties`-guard en cyclusdetectie voor het geval dat niet
gebeurt (zie hieronder).

De indeling per ronde koppelt spelers zo dicht mogelijk bij elkaar op de ranglijst,
vermijdt herhaalde paringen via een backtracking-zoektocht, en balanceert wit/zwart op
basis van eerdere kleurbalans.

## Belangrijke variant-keuzes

De bronnen (nl.wikipedia.org/wiki/Keizersysteem en diverse clubpagina's) laten op
verschillende punten ruimte voor clubspecifieke varianten. Onderstaande keuzes zijn
allemaal via `KeizerConfig` aan te passen zonder de code te wijzigen:

- **Puntfracties zijn exacte breuken (`fractions.Fraction`), geen floats.** De
  vastpunt-vergelijking in de herberekening vergelijkt rangordes tussen iteraties;
  drijvende-kommagetallen zouden daar op termijn valse verschillen kunnen opleveren.
- **Eén globale waardecijferset per iteratie, niet één per ronde.** Dit is de lezing die
  de bronnen het beste ondersteunt en die "itereer tot vast punt" zinvol maakt.
- **`volledige_herwaardering_vanaf_ronde`** (sommige clubs herberekenen na verloop van
  tijd niet meer alle rondes): rondes vóór dat rondenummer worden bevroren op de
  waardecijfers die golden toen dat punt bereikt werd (een eigen fixed-point-run over
  alleen die vroege rondes); rondes erna blijven altijd volledig meedraaien. Standaard
  staat dit uit (`None` = alles blijft altijd herwaardeerbaar).
- **Sonneborn-Berger** is standaard gebaseerd op bordpunten (de klassieke SB-definitie),
  niet op Keizerpunten -- instelbaar via `sonneborn_berger_basis`.
- **"Gespeeld" (Gsp) en "WP" tellen alleen echte partijen**, geen bye/afmelding/afwezig.
  Dat is een bewuste keuze voor symmetrie tussen die twee kolommen; punten uit
  bye/afmelding tellen natuurlijk wel gewoon mee in de Keizerpunten-kolom.
- **Perc (scorepercentage) = bordpunten / gespeeld × 100**, losstaand van de
  Keizerpunten-weging -- de gangbare betekenis van "scorepercentage" in clubtabellen.
- **Extra afwezigheidskolommen (On/Ng/Nbs/Zk e.d.)** zijn een generiek uitbreidingspunt:
  `KeizerConfig.extra_afwezigheidscodes` is een `dict[code, fractie]`; elke sleutel wordt
  automatisch een kolom in de tabel. De vier vaste regels (vrij/afgemeld/afwezig/extern)
  zitten in aparte, met naam benoemde velden omdat de opdracht die expliciet noemt.
- **Kl (kleur laatste ronde) en Al (kleuralternering)** zijn niet met zoveel woorden
  gedefinieerd in de bronnen. Kl toont de kleur uit de laatst *gespeelde* partij (niet
  de laatste ronde als die een bye/afmelding was); Al toont het verschil
  wit-partijen − zwart-partijen als ondertekend getal.
- **Tiebreak-volgorde is niet alleen cosmetisch.** `KeizerConfig.tiebreak_volgorde`
  bepaalt ook in welke volgorde plekken (en dus waardecijfers) bij een gelijke stand
  tijdens de herberekening worden uitgedeeld. Zonder een sluitende, deterministische
  ordening zou die toekenning bij gelijke standen willekeurig zijn.

### Een inherente eigenschap, geen bug: niet-convergentie

Bij te weinig onderscheidende informatie heeft de herberekening soms wiskundig gewoon
geen vast punt. Het duidelijkste voorbeeld: twee spelers die alleen tegen **elkaar**
remise speelden. Wie er op enig moment bovenaan staat, geeft de ander (via de
remise-regel) een hoger aantal punten dan zichzelf -- dus de rangorde blijft eeuwig
omslaan. Dat is geen implementatiefout maar een eigenschap van het naïeve systeem zelf
(zie ook `test_convergence.py`). De engine detecteert dit expliciet (via cyclusdetectie,
niet pas na het opbranden van `max_iteraties`) en meldt het duidelijk in plaats van een
willekeurige uitkomst te presenteren. In de praktijk verdwijnt dit vanzelf zodra spelers
ook tegen anderen hebben gespeeld -- meer verbindende partijen breken de symmetrie.

## CLI: end-to-end voorbeeld

```bash
keizer nieuw competitie.json "Clubcompetitie 2026"
keizer speler toevoegen competitie.json "Jan Jansen" --seed 1800
keizer speler toevoegen competitie.json "Piet Pietersen"
keizer speler toevoegen competitie.json "Klaas Klaassen"
keizer speler toevoegen competitie.json "Marie de Vries"

keizer indelen competitie.json
# -> indeling ronde 1: Jan Jansen (wit) - Piet Pietersen (zwart)
#                       Klaas Klaassen (wit) - Marie de Vries (zwart)

keizer uitslag competitie.json 1 "Jan Jansen" "Piet Pietersen" wit
keizer uitslag competitie.json 1 "Klaas Klaassen" "Marie de Vries" zwart
# (bewust twee beslissende uitslagen hier -- zie "een inherente eigenschap, geen bug"
#  hierboven voor waarom een geïsoleerde remise in ronde 1 tussen precies twee spelers
#  de herberekening juist zou laten oscilleren)

keizer stand competitie.json
keizer stand competitie.json --csv > ronde1.csv
```

Iedere subopdracht leest `competitie.json`, past er iets op toe, en schrijft het weer
weg -- er draait geen server, de staat leeft in het bestand. Zie ook
`examples/mini_toernooi.py` voor een volledig doorgerekend voorbeeld via de Python-API
in plaats van de CLI:

```bash
python examples/mini_toernooi.py
```

## Architectuur

```
src/keizersysteem/
├── model.py       # Onveranderlijke domeinklassen: Player, Partij, Ronde, Competitie
├── config.py       # KeizerConfig: alle instelbare regels, met Fraction-precisie
├── tiebreak.py      # Gedeelde, deterministische sorteervolgorde
├── scoring.py       # De fixed-point-herberekening -- een pure functie
├── pairing.py       # Backtracking-indeling per ronde
├── standings.py      # Ranglijsttabel (tekst + CSV) uit een StandResultaat
├── storage.py       # JSON-persistentie met schemaversie
└── cli.py           # typer-CLI bovenop dit alles
```

`scoring.bereken_stand(spelers, rondes, config) -> StandResultaat` is de kern: een pure
functie zonder I/O, dus rechtstreeks testbaar los van opslag of CLI.

## Ontwikkelen en testen

```bash
ruff check .
mypy src
pytest
```

De testsuite bevat losstaande tests per puntenregel, een expliciete
convergentie-/niet-convergentietest, backtracking-/kleurbalanstests voor de indeling,
een JSON-round-trip-test, en Hypothesis-property-tests (o.a.: de herberekening
termineert altijd netjes, punten/bordpunten blijven binnen geldige grenzen, de indeling
dekt iedereen precies één keer af). Eén test rekent een 4-speler/2-ronde-toernooi met de
hand door en legt de verwachte tabel vast als regressie-anker.
