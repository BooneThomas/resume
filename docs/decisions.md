# Technische keuzes

## Stijl en leesvolgorde

[Jake Gutierrez’ bron](https://github.com/jakegut/resume/blob/master/resume.tex) en [voorbeeld](https://github.com/jakegut/resume/blob/master/resume.png) inspireerden naam, dunne lijnen, inspringing en rechts uitgelijnde metadata. De LaTeX-macro’s zijn zelfstandig geschreven. Er is geen externe template nodig. De cv-inhoud krijgt hiermee geen open licentie.

De huidige standaard gebruikt [Inter 4.1 van The Inter Project Authors](https://github.com/rsms/inter/releases/tag/v4.1), onder de [SIL Open Font License 1.1](https://github.com/rsms/inter/blob/v4.1/LICENSE.txt). De ongewijzigde bestanden en copyrightvermelding staan in `assets/fonts/`. Statische TTF- en WOFF2-bestanden leggen de echte gewichten en optische varianten vast zonder afhankelijkheid van lokaal geïnstalleerde fonts of de interpretatie van variabele assen. De build controleert hun SHA-256 en de ingesloten PDF-fontnamen, Unicode-mapping en tekstposities. De website schakelt synthetische stijlen uit.

De pdf gebruikt één A4-kolom met marges van 13,5 mm. De maten in `template/style.tex` zijn PDF-punten (TeX `bp`, 1/72 inch), zodat ze overeenkomen met de referentie.

| Onderdeel | Inter-stijl | Grootte |
| --- | --- | --- |
| Naam | Bold 700 | 26 pt |
| Professionele titel en contacten | Regular 400 | 11 en 9,5 pt |
| Sectiekoppen | SemiBold 600, hoofdletters, circa 0,32 pt extra letterafstand | 11,8 pt |
| Instellingen, functies en projecten | Display SemiBold 600 | 11 pt |
| Tekst, bullets en datums | Regular 400 | 10 pt op 12,8 pt |
| Opleidingen en organisaties | Italic 400 | 10 pt |
| Categorielabels | SemiBold 600 | 10 pt |

De eerste sectiekop staat 21 pt onder de contactregel, gemeten tussen de basislijnen. Onder elke sectiekop staat een lijn van 0,4 pt. De inhoud springt 7 pt in en de bullettekst 22 pt. De lijst voegt 1,2 pt tussen bullets toe. Tussen opeenvolgende items komt 4 pt boven op de normale afstand. Eén A4 heeft de voorkeur zolang de inhoud comfortabel leesbaar blijft. Twee A4’s zijn toegestaan voor relevante werkervaring en projecten. Beide lengtes doorlopen dezelfde controles zonder lengtewaarschuwing. Een derde pagina blokkeert de build van de volledige of publieke pdf.

LaTeX meet elk item met de bestaande Inter-opmaak en telt bij het eerste item de sectiekop mee. Als de resterende ruimte te klein is, begint het blok op de volgende pagina. Een item dat zelf langer is dan een pagina mag doorlopen. De pdf-controle blokkeert een losse sectiekop aan het einde van pagina één. De bronvolgorde blijft leidend. De eigenaar bepaalt welke informatie op pagina één voorrang krijgt. De website blijft doorlopend en vraagt bij afdrukken om items bij elkaar te houden.

De [optische Display-uitvoering van Inter](https://rsms.me/inter/) geeft titels compactere lettervormen. Een breedtemeting reserveert 7 pt vóór het rechtsveld. Projectregels tonen alleen naam en eventueel jaartal. Technologieën staan in de bullets. Bij overloop breekt de tekst af en komt het rechtsveld rechts op de volgende regel. De regel kent geen projectnamen. De template bewaart korte slotgroepen bij bullets bij elkaar.

Rechtsvelden gebruiken gemeten tekstbreedte, flexibele ruimte en een terugval naar twee regels. Poppler groepeerde op één regel geplaatste jaartallen anders soms in een eigen kolom. Daarom bevat zo’n regel een PDF ActualText-weergave van dezelfde tekst. De controle vergelijkt de volledige Poppler-volgorde met een onafhankelijke bronwandeling. Sectiekoppen gebruiken eveneens ActualText om de originele schrijfwijze bij extractie te behouden. Daarnaast vergelijkt pypdf de getekende tekst onafhankelijk met de bron, met uitsluitend de koppen in hoofdletters en zonder opmaakspaties. De layout-extractie en paginabeelden blijven beschikbaar voor diagnose. Een expliciete koppeling kan over meer dan één annotatie lopen.

Alleen het lijstteken, de verticale streep bij contacten en talen, en de dubbele punt na een los skill-label zijn gegenereerde leestekens. Bij afbreking tussen contacten verdwijnt de scheiding. Zichtbare lange links mogen aan een leesteken afbreken. De vergelijking herstelt alleen regelovergangen binnen bekende lange linktekst en de bekende contactgrens. Andere spaties worden samengevoegd en Unicode wordt naar NFC genormaliseerd.

## Publicatie en privacy

De platte HTML-pagina gebruikt lokale stijlen, Inter uit `fonts/`, echte links en relatieve paden. De navigeerbare download staat buiten het gecontroleerde cv-blok. De enkele titelregel komt ook boven de README. De profielkoppelingen volgen de publieke contactselectie. De pagina-afbeeldingen worden op 216 dpi met een witte achtergrond uit dezelfde geselecteerde PDF gemaakt. De naam van die PDF blijft stabiel. Alleen lokaal goedgekeurde bytes worden overgenomen. Een push kan daarna via GitHub Pages de map docs publiceren. Er draait geen CI op de privébron.

De korte code verwijst naar de SHA-256 van een manifest met bronbytes, selectie, generator, template, fonts, licentie, schema, lockbestand, gereedschapsversies en uitvoerhashes. Een vaste buildtijd en weglaten van het variabele PDF-ID verminderen verschillen. Gebruik de metadata-datum niet als inhoudelijke datum. Een andere omgeving kan andere bytes geven. Het vorige akkoord en de vorige vrijgaven blijven intact. De controles beschermen tegen fouten bij normaal lokaal gebruik. Een persoon met schrijfrechten kan ook controlebestanden aanpassen.

Inhoud en tijdelijke diagnostiek blijven op de eigen machine. Het uitsluiten van Git-bestanden vervangt geen schijfbeveiliging, veilige back-up of beoordeling van de verwerkingsinstellingen van je editor en agent. Bij een schemawijziging eerst lokaal kopiëren en tekst, volgorde en alle linkdoelen voor en na vergelijken.
