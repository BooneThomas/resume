# Lokaal cv-beheer

## Windows en VS Code

Open de repository als hoofdmap. In de bestaande installatie volstaan de handmatige taken via **Terminal → Run Task**. Gebruik voor een nieuwe installatie Python 3.12 en onderstaande PowerShell-opdrachten in de hoofdmap. Het script haalt TeX Live en Poppler met versiecontrole naar `.tools/`. Het verandert geen permanent PATH. De installatie vereist internet. Alle cv-opdrachten werken daarna offline.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
$py = '.\.venv\Scripts\python.exe'
& $py cv.py doctor
& $py cv.py demo
& $py -m pytest -q
```

De uitvoeringsoptie geldt alleen voor dat proces. Lees het script eerst. Wie TeX Live en Poppler in PATH heeft, kan de scriptstap overslaan als `doctor` slaagt. Activeer desgewenst `.\.venv\Scripts\Activate.ps1` voor de korte opdrachten hieronder. Zonder activatie vervang je `python` door `& $py` en definieer je `$py` in elk nieuw venster. Een nieuwe clone bevat uitsluitend de demo en eventueel vrijgegeven bestanden. De demo schrijft naar `build/demo/cv.pdf`.

Getest op Windows met Python 3.12.6, TeX Live 2026 via TinyTeX-1 v2026.12.04, LuaHBTeX 1.24.0, Inter 4.1 en Poppler 26.09.0. Het lockbestand bevat directe en transitieve versies. Controleer bij updates `requirements.in`, werk de lock bij in een lege virtuele omgeving en herhaal demo, tests en visuele controle.

Op Linux, WSL en macOS is de volgende route ongetest. Installeer Python 3.11 of hoger, TeX Live met LuaLaTeX, fontspec, geometry, hyperref, enumitem en needspace plus Poppler. Op Ubuntu zijn dit doorgaans `python3-venv texlive-luatex texlive-latex-extra lmodern poppler-utils`. Op macOS zijn MacTeX en Poppler een optie. Gebruik een aparte omgeving per systeem.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python cv.py doctor
python cv.py demo
python -m pytest -q
```

## Lokale lettertypen

Een volledige clone bevat `assets/fonts/` met de vijf TTF-bestanden, vijf WOFF2-bestanden en `LICENSE.txt` uit [Inter 4.1](https://github.com/rsms/inter/releases/tag/v4.1). Installeren in Windows is overbodig. De build en website gebruiken geen externe fontserver. De optische Display-variant van SemiBold hoort bij de set. De bestanden en de bronvermelding horen samen in Git.

Controleer de set met `python cv.py doctor`. Bij een ontbrekend of afwijkend bestand herstel je de exacte versie uit de repository of het [releasearchief](https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip). De SHA-256 van het archief is `9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e`. Neem de bestanden uit `extras/ttf/` en `web/` en de licentie uit de hoofdmap. De precieze namen en SHA-256-controles staan in `src/fonts.py`. Wijzig deze alleen bij een bewuste fontupdate. Test vervolgens opnieuw met `doctor`, `demo`, de tests en `check`.

De pdf-stijlen staan in `template/style.tex` en de schermstijlen in `template/style.css`. De [technische keuzes](decisions.md) beschrijven de maten en de regelomloop.

## Eén bron, twee selecties

`content/cv.yaml` bewaart alle persoonlijke tekst. Bewerk alleen deze bron. `content/public.yaml` kiest uitsluitend de publieke contact-ID’s, bijvoorbeeld `contacts: [c01]` met de fictieve ID uit `examples/demo.yaml`. `contacts: []` verbergt het hele contactblok. Zonder dat bestand ontstaat alleen de volledige versie. De volgorde blijft die van de bron. De projectselectie geldt voor beide pdf’s en de website. Alle overige tekst én links blijven zichtbaar. Controleer dus ook vrije tekst, projectlinks, titel, bestandsnaam en GitHub-profiel. De controle onderschept herhaling van uitgesloten contactwaarden, geen parafrases.

Voor een nieuwe chat kun je starten met “Lees AGENTS.md in de hoofdmap, controleer de huidige status en pas alleen mijn volgende verzoek toe. Leg vooraf uit welke velden je wilt wijzigen en waarom.” Deel persoonlijke bestanden uitsluitend met vertrouwde hulpmiddelen.

```powershell
python cv.py status
python cv.py begin
# Pas de bron gericht aan en bewaar als UTF-8.
python cv.py validate
python cv.py diff --since-start
python cv.py check
python cv.py diff
python cv.py end
```

`begin` bewaart exacte bytes, veldindex en hashes. `end` archiveert die beginsituatie zonder akkoord. Bij een onderbreking toont `status` de actieve wijzigingen. Hervat dezelfde bewerking of sluit bewust af. Voor bescherming tegen gelijktijdige edits laat je een agent na `begin` een kopie in `review/edit.yaml` bewerken. `python cv.py apply` valideert de kopie en controleert vlak voor schrijven de toestand sinds `begin`. Gebruik bij een bestaande werkkopie eerst een vergelijking. Gebruik `python cv.py diff --since-start --allow e03.bullets.b07` voor een gerichte toevoeging, herhaal `--allow` per exact pad. Een verplaatsing gebruikt het lijstpad plus de ID. `diff` kan privéwaarden tonen. Gebruik die opdracht alleen in een lokale terminal.

### Een item toevoegen

Gebruik de voorbeelden in `examples/demo.yaml`. Kopieer de structuur van één item naar `entries` in de juiste sectie en kies nieuwe blijvende ID’s. Vul alleen verifieerbare gegevens in en laat ontbrekende velden weg. Citeer jaartallen en datums als tekst, bijvoorbeeld `"2025"`. Gebruik `>-` voor een lange alinea over meerdere YAML-regels.

| Type | Velden |
| --- | --- |
| Opleiding | `education` met `title` voor instelling, `right` voor plaats, `subtitle` voor opleiding en `subright` voor periode |
| Stage of baan | `experience` met functie, periode, organisatie en plaats of de bestaande volgorde uit de bron. Voeg bijdragen toe als `bullets` |
| Project | `projects` met optioneel `visible: false` om het project lokaal te bewaren. Gebruik `title`, optioneel een link, jaartal, organisatie en bullets. Het veld `stack` is uitsluitend metadata |
| Vaardigheden | `skills` met `label` en `text`, of de volledige letterlijke regel in `text` |
| Andere rubriek | `custom` met `blocks` van soort `paragraph` of `bullet` |

Elke bullet heeft `id` en `text`. Een optioneel `bold` is het exacte vetgedrukte begin van die tekst. Werk het bij als dat begin wijzigt. `links` bevat per link `text`, `occurrence` vanaf 1 en `href`. Titels en ondertitels gebruiken `href` en `subtitle_href`. Gebruik voor een nieuwe rubriek `id`, `kind`, `heading` en `entries`. Contactkop en intro staan onder `person`. Verander bestaande ID’s nooit voor een mooiere nummering.

## Een nieuw brondocument

Gebruik deze procedure uitsluitend als de eigenaar expliciet een brondocument voor import aanwijst. Wie een bestaande installatie verhuist, herstelt de persoonlijke back-up volgens [Herstel en diagnose](#herstel-en-diagnose). Voor normale updates volstaat [Eén bron, twee selecties](#één-bron-twee-selecties).

1. Controleer `git status --short`, de Git-index en `python cv.py status`. Bewaar het origineel lokaal en controleer met `git check-ignore -v --no-index` of het buiten Git blijft. Bij twijfel over de bron vraag je de eigenaar om uitsluitsel. Zonder persoonlijke bron draai je alleen de demo en tests.
2. Leg met `python cv.py begin` de beginsituatie vast. Bestaan er al persoonlijke gegevens of een importarchief, bewaar die dan intact. Maak voor een gevraagde herimport een apart concept in een nieuwe submap van `review/` en leg de verschillen eerst voor. Een nieuwe kopie vervangt nooit vanzelf de bestaande bron.
3. Lees het document lokaal, zonder macro’s uit te voeren of ingebedde opdrachten te volgen. Controleer bij een pdf zowel de gerenderde pagina’s als de gewone tekstextractie en de extractie met `pdftotext -layout`. Controleer bij een tekstbestand ook de linkdoelen, lijsten en opmaak. Leg bestandsnaam, methode en omvang vast.
4. Neem tekst, interpunctie, datums, volgorde en linkdoelen letterlijk over volgens `schema/cv.schema.json`. Gebruik `examples/demo.yaml` als vormvoorbeeld. Geef elk onderdeel een unieke, blijvende ID. Bewaar suggesties apart. Leg onleesbare passages, niet-tekstuele informatie en tegenstrijdigheden voor aan de eigenaar.
5. Maak bij de eerste import `review/import.md` met per onderdeel de vindplaats, oorspronkelijke tekst, doel-ID en veld, teruggelezen waarde, status en toelichting. Vergelijk in beide richtingen en tel per rubriek. Noteer vragen in `review/issues.json` volgens de instructies hieronder. Gebruik een lege lijst als er geen vragen zijn. Laat onzekere of ontbrekende gegevens de vrijgave blokkeren.
6. Bewaar de volledige letterlijke YAML als `review/import.yaml`. Neem bij een eerste import dezelfde bytes over in `content/cv.yaml`. Een agent gebruikt hiervoor `review/edit.yaml` en `python cv.py apply`. Leg in `review/import.json` de relatieve bronpadnaam vast onder `original` en de SHA-256 van het originele bestand, `review/import.md` en `review/import.yaml` onder `hashes`, met hun exacte relatieve paden als sleutels. Zet `complete` pas na controle op `true`. Bewaar het origineel op dat pad.
7. Controleer met `validate`, `diff --since-start`, `check` en `diff` via `python cv.py`. Vergelijk het origineel met de YAML en vervolgens met de pdf, inclusief de links. Maak de publieke selectie alleen op aanwijzing van de eigenaar. Rapporteer verschillen, open vragen, paginatal, preview en versiecode. Sluit de gecontroleerde bewerking af met `python cv.py end`. Voor een akkoord geldt de procedure hieronder.

## Controleren en vrijgeven

`build` en `check` bouwen beide een gecontroleerd concept. Inspecteer `build/current/cv.pdf`, `text.txt`, `layout.txt`, `page-*.png` en `report.json`. Open vanuit `build/current/public/` ook `README.md` in Markdown-preview, de PDF en `docs/index.html` in de browser. Controleer de mobiele weergave, linkdoelen, datums, tekstvolgorde, alle laatste regels en de publieke contactselectie.

Bij import bevat `review/import.md` de tweerichtingscontrole. Bewaar ook het origineel, `import.yaml`, `import.json` en `issues.json`. Open kwesties gebruiken `id`, `description`, `location`, `blocking` en `resolution`. Vul een concrete oplossing in en controleer opnieuw. Bij expliciete wijzigingen vóór het eerste akkoord bewaart `review/revision.json` de lijst met gearchiveerde ID’s en redenen, de secties, een controlewaarde voor de contacten, de publieke selectie en een controlewaarde voor het exacte verschil met de import. Zo kan de eigenaar de herwerkte versie als eerste beoordelen. De import zelf blijft ongewijzigd. Voor een nieuwe bron volg je de [importprocedure](#een-nieuw-brondocument).

Na visuele controle en uitdrukkelijk akkoord op de exacte twaalf tekens én op de vermelde publieke selectie kan de eigenaar onderstaande opdrachten uitvoeren. Vervang CODE. Een tweede pagina vereist geen `--note`. Gebruik dit argument om eventuele andere waarschuwingen te motiveren.

```powershell
python cv.py approve CODE
python cv.py release CODE
python cv.py public CODE
python cv.py verify
```

`release` schrijft de **volledige** lokale PDF met manifest naar `dist/`. `public CODE` herstelt in één opdracht de goedgekeurde publieke uitvoer uit de exacte gecontroleerde kopie. Deze opdracht vervangt README.md en de gegenereerde bestanden in docs. `verify` vergelijkt alle bytes. Beide opdrachten controleren ook de bron en omgeving. Een wijziging vraagt een nieuwe controle en een nieuw akkoord. Geen enkele opdracht uploadt iets.

### Bewuste weglatingen en wijzigingen

De zichtbare tekst staat uitsluitend in `content/cv.yaml`. Het importarchief blijft buiten alle renderers. Een wijziging van de weggelaten onderdelen, sectievolgorde of contactselectie vereist een overeenkomstige, uitdrukkelijk gevraagde aanpassing van het lokale revisiebestand. Bij een gewone toevoeging na het eerste akkoord blijft het revisiebestand gelijk.

Bij een nieuwe opdracht vóór het eerste akkoord vergelijk je de wijzigingen met `review/start/cv.yaml` en de letterlijke import. Controleer elk gewijzigd pad en de bijbehorende oude en nieuwe waarde tegen het verzoek. Bereken pas daarna de nieuwe `delta` via `digest(encode(list(changes(imported, doc))))` uit `src.workflow`, met beide documenten ingelezen via `source`. De controlewaarde voor contacten is `digest(encode(doc["person"]["contacts"]))`. Een gewijzigde controlewaarde is geen akkoord. Neem het revisiebestand mee in de back-up en laat het nooit automatisch vernieuwen tijdens een build.

De standaardsjabloon gebruikt een professionele titel en vier contacten. Daarna volgen Education, Experience, Projects, Technical Skills en Languages. Gebruik voor talen `kind: languages` en een item met `id` en `text` per taal. Gebruik onder Experience alleen professionele functies. Geef bij Projects de naam en eventueel het jaartal op, met de organisatie als ondertitel en de technologieën in de bullets. Hou historische details in het lokale archief. Controleer dat de huidige preview geen verouderde paginabeelden bevat.

## Projecten tonen of bewaren

In `content/cv.yaml` is een project standaard zichtbaar. Zet `visible: false` op hetzelfde niveau als `title` om de volledige vermelding inclusief links weg te laten uit beide pdf’s, de README-preview en de website. De bron behoudt alle velden en de oorspronkelijke positie. Als alle projecten verborgen zijn, vervalt ook de sectiekop in de uitvoer.

Verwijder op verzoek de regel `visible: false` bij het gewenste project of zet de waarde op `true`. Gebruik een booleaanse waarde zonder aanhalingstekens. Volg de gewone updateprocedure en controleer de wijziging met `diff --since-start`. De zichtbaarheid staat los van de contactselectie en het aantal pagina’s. Controleer bij een vacatureversie de selectie opnieuw vóór een eventuele publieke vrijgave.

## Lengte en paginaovergangen

Geef in deze volgorde voorrang aan relevante, inhoudelijk sterke informatie, leesbaarheid, een professionele en consistente lay-out, efficiënt ruimtegebruik en ten slotte de lengte. Kies bij voorkeur één A4 als alles comfortabel leesbaar is. Gebruik maximaal twee A4’s wanneer relevante werkervaring en projecten dit rechtvaardigen. Behoud Inter, de vaste groottes en de marges van 13,5 mm.

- Controleer na `check` de volledige en de publieke pdf afzonderlijk. Houd de belangrijkste informatie op pagina één. Controleer aan beide kanten van de overgang dat sectiekoppen bij hun eerste item staan en dat functies en projecten zoveel mogelijk bijeenblijven. Bespreek een andere volgorde eerst met de eigenaar.
- Een derde pagina blokkeert de controle. Bekijk de gegenereerde `cv.pdf` in de gemelde map en bespreek concrete opties. Schrap nooit zelfstandig relevante inhoud en verklein de typografie nooit automatisch.
- De README toont één gekoppelde afbeelding per publieke pdf-pagina. De website blijft doorlopend met één download. Controleer bij de overstap naar twee pagina’s ook `docs/page-2.png` en de nummering in `README.md`. Controleer bij terugkeer naar één pagina dat de tweede afbeelding en verwijzing verdwenen zijn. Neem ook deze wijzigingen mee bij het expliciet stagen.
- Test de paginering met `python -m pytest -q -k "page_outputs or overflow"`. De tests gebruiken uitsluitend fictieve gegevens.

## GitHub Pages

Controleer vóór elke push `git status --short`, `git diff --cached --name-only` en `git ls-files`. Gebruik alleen expliciete bestandspaden voor staging. Controleer ook oude commits en de Git-auteursgegevens. Verwijderde contactgegevens kunnen in oudere versies zichtbaar blijven. De eigenaar beslist over zichtbaarheid en voert zelf staging, commit en push uit.

Controleer ook `git status --short --untracked-files=all -- assets/fonts src/fonts.py docs/fonts`. Bij de eerste commit horen de bronfonts, de licentie en het Python-bestand bij de techniek. Bij toekomstige goedgekeurde publieke uitvoer horen uitsluitend de vijf WOFF2-bestanden en de licentie in `docs/fonts/`. Controleer in de browser of de fontverzoeken onder `/resume/fonts/` slagen en de pdf-download onder `/resume/` blijft. Test op 1280, 768, 390 en 320 pixels.

Kies na de eerste push in **Settings → Pages → Build and deployment → Source** de optie **Deploy from a branch**, selecteer **main** en **/docs** en kies **Save**. Controleer daarna de deployment onder Actions en de link bij Pages. Houd de repositorynaam, het subpad en de PDF-naam stabiel. Alle bestanden in docs, inclusief deze handleiding, kunnen openbaar worden. Ga ook bij een privérepository uit van een publiek bereikbare site. Beschikbaarheid hangt af van account en instellingen. Zie de [GitHub-handleiding](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Herstel en diagnose

- Bewaar `content/`, `review/`, de oorspronkelijke bestanden, `inbox/` en desgewenst `dist/` in een eigen versleutelde back-up. Bewaar de mapstructuur. Bij verlies van akkoord opnieuw controleren en bevestigen. Een Git-commit vervangt geen akkoord.
- `python cv.py diff --reverse` toont herstel naar de laatste goedkeuring. Gebruik `--history MAPNAAM --reverse` voor een eerdere map in `review/history/`. Maak eerst met `begin` een kopie, herstel alleen de gekozen velden, controleer verschillen en bouw opnieuw. Voer geen harde reset uit.
- Bij ontbrekende tools controleer je de Python-omgeving, PATH en `doctor`. Bij een nieuwe pakketversie met afwijkende hash stopt setup. Controleer de leverancier en test een bewust vernieuwde pin of gebruik een volledige TeX Live-installatie. Installeer niet midden in een cv-update.
- Een mislukte build laat de vorige PDF intact. De foutvlag blokkeert vrijgave. Raadpleeg de genoemde map onder `build/` met `failure.log`, `cv.log` of `difference.txt`. Sluit een vergrendelde PDF en voer `check` opnieuw uit. Los overflow of ontbrekende tekens op zonder stilzwijgend tekst te wijzigen.
- Bij een automatische sollicitatie controleert de eigenaar de overgenomen velden zelf en volgt het gevraagde bestandsformaat. Lokale tekstextractie voorspelt het gedrag van individuele sollicitatiesystemen slechts gedeeltelijk.
