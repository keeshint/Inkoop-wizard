# Inkoopselectietool

Open set eisen voor veilig inkopen door de overheid, met een selectietool die per inkoop de passende eisen kiest.

> **Status: concept.** De inhoud is nog niet vastgesteld.

**Tool:** https://keeshint.github.io/Inkoop-wizard/

## Wat de tool doet

De tool ondersteunt stap 1 (initiatief en behoefte) en stap 2 (voorbereiden en selecteren) van een inkoop. Na contractering gebruiken organisaties hun eigen tooling voor contract- en leveranciersmanagement.

1. **Organisatiecontext**: soort organisatie (gemeente, provincie, waterschap, gemeenschappelijke regeling, ministerie, zbo, andere BIO2-organisatie, of een bedrijf of instelling buiten de overheid), Cbw, sector, persoonsgegevens, zorg, soort product of dienst, inkoopvoorwaarden, AI. Hieruit volgt welke grondslag bij de eisen staat: de BIO2 alleen bij overheden, een sectorregeling alleen bij de eigen sector, de UV 2024/2690 alleen bij digitale dienstverleners (Cbb art. 4). Is een bedrijf een financiële entiteit, dan vraagt de tool naar DORA (Verordening (EU) 2022/2554, die voorgaat op de zorgplicht van de Cbw: Cbw art. 22) en toont hij per contractelement uit DORA art. 30 welke eis dat dekt.
2. **Te beschermen belang van het eigen systeem**: alleen voor het Rijk en zbo's (bijlage 1 Cbr, letterlijke tekst). De uitkomst bepaalt of het systeem cruciaal is en zegt niets over de leverancier.
3. **Wat krijgt de leverancier in handen?**: quickscan, gerubriceerde informatie en andere belangen die de nationale veiligheid raken. Hieruit volgt of het VIRBI 2025, de ABRO 2026, allebei of geen van beide geldt, en op welk TBB-niveau. Een bedrijf ziet deze stap alleen als het zelf een ABRO-opdracht uitvoert en het belang bij deze leverancier komt.

   Het VIRBI 2025 hoort bij de informatie, de ABRO bij de opdracht. Geldt de ABRO, dan staan de eisen aan de leverancier daarin. Krijgt een leverancier van het Rijk alleen informatie met rubricering Dep. VERTROUWELIJK zonder risico voor de nationale veiligheid, dan geldt D2.14. De maatregelen uit de bijlage van het VIRBI staan niet in de tool, want die richten zich tot de Rijksdienst.

   De Quickscan nationale veiligheid hoort bij de Toolbox veilig inkopen van de NCTV en gaat aan de tool vooraf: de toolbox signaleert of er een risico voor de nationale veiligheid is, de tool bepaalt welke eisen in het programma van eisen komen. De tool verwijst naar de toolbox en neemt de vragen niet over. De uitkomst komt in de onderbouwing en geeft meldingen in deze stap en bij vraag B99 (locatie en jurisdictie), maar zet zelf geen eisen aan. Alleen D2.08 krijgt bij een risico een aanvulling: toestemming vooraf voor nieuwe onderaannemers met toegang.
4. **Reikwijdte ABRO**: alleen als de ABRO geldt.
5. **Belang voor de organisatie (BIA of impacttabel)**: kies de uitkomst van een eigen BIA (zeer laag t/m zeer hoog, met verplichte verwijzing) of schat de business impact in met de impacttabel. Voor bedrijven is de tabel alleen een hulpmiddel. De tabel heeft de 21 aspecten van bijlage 2 van de Cyberbeveiligingsregeling sector overheid (Cbr); per cel is de letterlijke tekst te tonen. Het hoogste aspect geeft het belang. Of het systeem cruciaal is, hangt af van de bestuurslaag: decentraal bij hoog of zeer hoog (art. 4, derde lid, Cbr), Rijk bij TBB3 of hoger (tweede lid), waterschap bij hoog of zeer hoog (art. 7, tweede lid, Cyberbeveiligingsregeling IenW). Zeer laag of laag geeft belangniveau laag, middel geeft midden, hoog of zeer hoog geeft hoog. De tabel geeft ook een indicatief BIV-profiel en de hersteldoelen RPO en RTO. De soevereiniteitseisen gelden alleen als een BIA of risicoanalyse (ook die voor nationale veiligheid) een risico door locatie of jurisdictie toont; de opdrachtgever vult dan verplicht in welk document dat risico toont en welk risico het is.

   De impacttabel is geen baselinetoets. De Generieke Baselinetoets BIO2 bepaalt of een aanvullende risicoanalyse nodig is; de tool bepaalt welke eisen in het programma van eisen komen. Daarom telt aspect 21 (privacy) in de tool mee en in de toets niet. De korte celteksten zijn wel uit de toets overgenomen.
6. **Eisen en export**: de eisen die van toepassing zijn, op onderwerp (elke eis één keer, `model/onderwerpen.yaml`) of op bron (een eis onder elke norm), met MoSCoW, toepassingsafweging, verificatie per belangniveau en bronnen. Export als Excel, CSV of PDF; antwoorden opslaan en later weer laden. De eisen staan per norm in een uitklapbare lijst, met een keuze voor leverancier, eigen organisatie of beide. Een eis die op meer normen steunt, staat onder elk van die normen; in de PDF en de volledige download staat hij één keer. Per norm is er ook een eigen download.

| Domein | Betekenis | Waar de eis terechtkomt |
|---|---|---|
| D1 | Eigen organisatie | Interne maatregel, niet in de aanbesteding |
| D2 | Leverancier als organisatie | Contract of verwerkersovereenkomst |
| D3 | Product of dienst | Programma van eisen |

### Belangniveau laag is de ondergrens voor iedereen

De eisen op belangniveau laag zijn gelijk voor elke organisatie. Alleen de grondslag verschilt: de Cbw (art. 21) en het Cbb, de BIO2, de AVG of de eigen risicoanalyse. De tien zorgplichtmaatregelen zijn een plicht van de opdrachtgever; de leverancierseisen helpen om eraan te voldoen. Belangniveau laag bepaalt dat een maatregel er is, midden en hoog bepalen hoe zwaar die is en hoe die wordt bewezen (`per_niveau` in de eis). Eén uitzondering: BIO2-organisaties vragen ook op belangniveau laag bewijs van een onafhankelijke derde (5.20.03), andere organisaties een eigen verklaring.

Het belangniveau is een eigen indeling van de tool; de BIO2 en de Cbw kennen haar niet. Het is ook niet het borgingsniveau uit PLC (Proportioneel Leveranciers- en Contractbeheer, IBD), waar de indeling in drie niveaus van afgeleid is. PLC beoordeelt de leverancier, de tool het proces of de applicatie. De uitkomsten kunnen dus verschillen. In de YAML-bestanden heten de niveaus `n1` (laag), `n2` (midden) en `n3` (hoog).

### Zo weinig mogelijk vragen

Volgt een antwoord uit een eerder antwoord, dan vult de tool het vast in, met de reden erbij. In `vragen/` staat dat onder `vooraf`. De gebruiker kan het wijzigen; bij een antwoord dat uit een wet volgt (`wet: true`) geeft de tool dan een melding. Een vervolgvraag die maar bij een antwoord hoort, kan als pop-up verschijnen (`popup_bij`).

### Inkoopvoorwaarden (vraag H)

`model/inkoopvoorwaarden.yaml` zegt per eis wat de GIBIT 2025, ARBIT-2022 (met of zonder addendum voor de Cbw en de Wwke), ARVODI-2025, ARIV-2026, AIP 2022, AWBIT-2023, AWVODI-2018 en AWIV-2018 al regelen: `regelt` (staat er ook in), `lichter` (de voorwaarden vragen minder) of `botst` (de voorwaarden zeggen iets anders). De tool toont dat bij de eis, in de export en op de pagina "Bronnen en relaties". Er vervalt geen eis. De teksten zijn een samenvatting in eigen woorden; de voorwaarden zelf gelden.

### Operationele technologie (OT)

Bij OT komen er vijf eisen bij (`eisen/ot/`) en krijgen vier bestaande eisen een aanvulling. De CSIR van Rijkswaterstaat en Het Waterschapshuis staat als bron bij die eisen. De BIO2 vraagt om OT mee te nemen, maar schrijft de CSIR niet voor; de CSIR maakt een eis dus niet verplicht. De tool vraagt niet naar het weerstandsniveau van de CSIR: van de 203 maatregelen in paragraaf 2.2 tot en met 2.10 gelden er 174 op alle vier de niveaus.

### Eigen keuzes zijn invulvelden

Een getal of termijn die in geen norm staat, komt niet als eis van de tool in het programma van eisen. De tekst krijgt dan een invulveld (`{veld:id}`, beschreven onder `invulvelden`), met een voorbeeld en de tekst "keuze van de opdrachtgever, geen norm". Vult de opdrachtgever niets in, dan blijft er een open plek. Is een hele eis een eigen keuze, dan staat `eigen_keuze: true` in de eis.

### Normen worden samengevoegd, niet gestapeld

De basis is de Cbw, met voor overheden de BIO2. Zorg (NEN 7510), fiscale gegevens, ABRO en VIRBI komen daar alleen bij als ze van toepassing zijn. Ze kunnen de basis verzwaren, niet verlichten: is een aanvullende norm op een punt lichter, dan blijft de basis gelden (vergelijk Cbr art. 5, tweede lid: een ander normenkader mag alleen als het minstens gelijkwaardig is). Uitzondering: soms zegt de wet zelf dat een andere regeling in de plaats komt, zoals DORA (Cbw art. 22) en de NIS2-uitvoeringsverordening (EU) 2024/2690 (Cbb art. 4).

Elk onderwerp heeft één eis, met alle normen die hetzelfde vragen als bron. Zo werkt een ISMS ook: één maatregel dekt meer normen af. Vraagt een norm echt meer, dan staat dat als `aanvullingen` bij dezelfde eis en verschijnt het alleen als die norm geldt (bijvoorbeeld bij persoonsgegevens of zorggegevens). Bij verschillende termijnen geldt de strengste termijn die uit een norm volgt. De ABRO 2026 blijft als letterlijke set apart, omdat die tekst niet wordt herschreven.

Een plicht die de leverancier al rechtstreeks uit de wet heeft, wordt geen eis, tenzij de opdrachtgever er iets extra's of een bewijsstuk voor nodig heeft. De opdrachtgever is geen toezichthouder. De CE-markering uit de Cyber Resilience Act staat daarom als controlepunt bij de eigen organisatie (D1.13) en niet als leverancierseis. Bij AI geldt hetzelfde, maar heeft de opdrachtgever als gebruiker ook eigen plichten uit de AI-verordening (D1.15 tot en met D1.17 en D1.19).

`scripts/test_ondergrens.py` controleert dat op belangniveau laag alle tien maatregelen een leverancierseis hebben, bij elk soort product of dienst.

De tool vervangt de eigen risicoanalyse niet.

## Datamodel

Alle inhoud staat in YAML-bestanden. Het build-script maakt er één JSON-bestand van voor de tool.

```
eisen/<categorie>/<id>.yaml    één bestand per eis; vervallen eisen blijven staan maar gaan niet mee naar de tool
bronnen/<kader>.yaml           artikelen en maatregelen per kader (BIO2, Cbw, AVG, ABRO, ...)
                               ABRO2026.yaml bevat de volledige ABRO 2026 met de TBB-niveaus per eis
                               BIO2.yaml bevat alle overheidsmaatregelen uit deel 2 van BIO2 v1.3, Staatscourant 2026, 7416 (alleen de Staatscourant-versie is officieel)
vragen/<n>-<stap>.yaml         de vragen per stap, met berekeningen voor TBB en belangniveau
regels/activatie.yaml          wanneer een eis geldt
model/bronlinks.yaml           adres van elke norm op internet
model/versie.yaml              versienummer en online adres
model/categorieen.yaml         indeling van de eisen
model/beheersmaatregelen.yaml  doel van de 93 beheersmaatregelen uit ISO 27002, in eigen woorden (geen normtekst)
model/dreigingen.yaml          dreigingencatalogus: IBD-dreigingenlijst met ISO/IEC 27005-codes als index, plus TX- en AVG-dreigingen
duiding/<kader>.yaml           duiding per normregel: BIV, dreigingen, gevolg bij ontbreken en (voor de opdrachtnemer) een PvE-tekst
model/abro-reikwijdte.yaml     welke ABRO-hoofdstukken gelden per aard van de opdracht (ABRO p. 3 en bijlage 11)
schema/                        JSON-schema per soort bestand
scripts/build.py               controleert alles en bouwt docs/data/model.json
scripts/import_abro.py         leest de ABRO 2026 opnieuw in uit de pdf van de Staatscourant
scripts/import_bio2.py         leest deel 2 van de BIO2 opnieuw in uit de Staatscourant-pdf (Stcrt. 2026, 7416)
scripts/import_eu_publicatieblad.py  leest gekozen artikelen uit DORA en de gedelegeerde verordeningen 2024/1773 en 2025/532
scripts/import_openstandaarden.py  leest de Instructie rijksdienst (open standaarden) en het Besluit over HTTPS en HSTS
scripts/import_sectorregelingen.py  leest de zorgplichtartikelen uit de vijf sectorregelingen bij de Cbw (Staatscourant, html)
scripts/import_archief.py      leest de Archiefwet, het Archiefbesluit en de Archiefregeling 2026 uit de rtf van wetten.overheid.nl
scripts/import_csir.py         leest de maatregelen uit hoofdstuk 2 van de CSIR 3.4 (Rijkswaterstaat en Het Waterschapshuis) letterlijk in
scripts/import_wet.py          leest Cbw (Stb. 2026, 187), Cbb (Stb. 2026, 189) en Cbr (Stcrt. 2026, 27679) volledig in uit de officiële pdf
scripts/import_avg.py          leest de AVG (PB L 119, 4.5.2016) in en past de rectificaties van 2018 en 2021 toe
scripts/import_eu.py           leest een EU-verordening uit het Publicatieblad (L-serie) in: UV 2024/2690 en CRA (Verordening (EU) 2024/2847, met rectificaties)
scripts/import_eu_geconsolideerd.py leest de geconsolideerde AI-verordening in (xhtml, met de wijziging door Verordening (EU) 2026/1744)
scripts/import_cbr_bijlage1.py leest bijlage 1 (te beschermen belangen centrale overheden) van de Cbr letterlijk in naar model/tbbtabel.yaml
scripts/import_cbr_bijlage2.py leest bijlage 2 (impactniveaus decentrale overheden) van de Cbr letterlijk in naar model/impacttabel.yaml
scripts/import_baselinetoets.py leest de impactaspecten uit de Generieke Baselinetoets BIO2 3.3 (xlsx) naar model/baselinetoets.yaml
docs/index.html                de tool (GitHub Pages)
docs/versie.json               versie en controlecode; elke kopie vergelijkt zich hiermee
docs/inkoopselectietool.html        de hele tool in een enkel bestand (gemaakt door build.py, niet in git)
docs/xlsx.js                   schrijft het Excel-bestand in de browser, zonder externe bibliotheek
```

### Relaties

```
eis ──activatie──▶ regel ──voorwaarde──▶ vraag (of afgeleide waarde: tbb, belangniveau)
eis ──bronnen────▶ bron ──koppelingen──▶ bron in ander kader (bijv. BIO2 → ISO 27002)
eis ──categorie──▶ categorie
```

Het build-script controleert elke relatie, zoals een database met foreign keys dat doet: een eis mag alleen naar bestaande bronnen, regels en categorieën verwijzen, en een regel alleen naar bestaande vragen en geldige antwoorden. Daarnaast maakt het een omgekeerde index, zodat de tool per bron laat zien welke eisen eraan hangen (tabblad **Bronnen en relaties**).

Een eis ziet er zo uit:

```yaml
id: D2.09
titel: Continuïteitsplan voor de dienst
domein: D2
categorie: d2-leverancier
eis: De leverancier heeft een continuïteitsplan voor de dienst ...
niveau: normatief          # verplicht, normatief of aanbevolen
moscow: must
activatie: always          # regel-id uit regels/activatie.yaml
van_toepassing:
  belang_min: n2          # vanaf belangniveau midden
verificatie:
  n1: N.v.t.
  n2: Continuïteitsplan aanwezig; sluit aan op de hersteldoelen.
  n3: Jaarlijkse test aantoonbaar; ...
bronnen:
- Cbb:10-lid-2
- BIO2:5.20.01
- ISO27002:5.20
status: concept            # concept, beoordeeld (inhoudelijk akkoord), vastgesteld (door de beheerder) of vervallen
```

## Bronteksten

Teksten uit de BIO2, wetten en EU-verordeningen zijn openbaar gepubliceerd (Staatscourant, Staatsblad, EUR-Lex) en mogen in `bronnen/` worden opgenomen. Van ISO 27002, NEN 7510, NEN 7512 en NEN 7513 staan alleen nummers en titels in de repository, behalve voor zover de tekst via de BIO2 in de Staatscourant is gepubliceerd.

## Bijdragen

Zie [CONTRIBUTING.md](CONTRIBUTING.md). Via **Issues** kun je zonder Git-kennis een nieuwe eis of een wijziging voorstellen. In de tool staat bij elke eis een link "Wijziging voorstellen".

## Lokaal werken

```bash
pip install -r scripts/requirements.txt
python scripts/build.py
python scripts/test_ondergrens.py
open docs/index.html
```

## Publicatie en beheer

Bij elke wijziging op `main` controleert GitHub Actions alle bestanden en publiceert de tool op GitHub Pages. `main` is beschermd: wijzigingen lopen via een pull request en de controle moet slagen.

## Licentie

- **Code** (toolpagina, build-script, schema's, workflow): [EUPL-1.2](LICENSE)
- **Inhoud** (eisen, bronnen, vragen en regels): [CC BY 4.0](LICENSE-inhoud)

Bij hergebruik van de inhoud: vermeld de bron en geef aan of je iets hebt gewijzigd.

De licentie geldt niet voor materiaal van derden, zoals de titels van ISO- en NEN-normen en de tekst van de CSIR (Rijkswaterstaat en Het Waterschapshuis). Daarvoor blijven de voorwaarden van de rechthebbende gelden.

## Normteksten worden niet gewijzigd

De teksten in `bronnen/` zijn de norm zelf, letterlijk overgenomen uit de officiële publicatie (Staatscourant,
Staatsblad, Publicatieblad van de EU). Ze worden **nooit met de hand aangepast**, ook niet bij een kennelijke fout.
Volledige kaders (BIO2, ABRO 2026) worden alleen gevuld door de importscripts in `scripts/`. Wie een fout of
verbetering in een norm ziet, dient een wijzigingsverzoek in bij de beheerder van die norm; een nieuwe versie wordt
na publicatie opnieuw geïmporteerd. Onze eigen lezing van de norm staat apart, in `duiding/`.

## Beheersmaatregelen zonder overheidsmaatregel

De BIO2 heeft bij 39 van de 93 beheersmaatregelen uit ISO 27002 geen overheidsmaatregel. Ze gelden wel: volgens de inleiding van deel 2 gebruikt de entiteit dan de implementatierichtlijn uit ISO 27002, en onderbouwt zij een afwijking met een risicoanalyse in de Verklaring van Toepasselijkheid. De tool toont daarom alle 93 beheersmaatregelen, met een verwijzing naar de norm en een doel in eigen woorden. De tekst van ISO 27002 zelf nemen we niet over.

## Duiding per normregel

De normtekst (`bronnen/`) en de duiding (`duiding/`) staan bewust in aparte bestanden. De importscripts
overschrijven `bronnen/` bij een nieuwe versie van een norm; de duiding blijft dan staan en is per regel
in de geschiedenis te volgen.

Per normregel:

- **BIV**: welke kwaliteitsaspecten de regel beschermt (B, I en/of V);
- **dreigingen**: codes uit `model/dreigingen.yaml`. Een dreiging is een neutrale, conceptuele beschrijving van wat er mis kan gaan;
- **kwetsbaarheden** (optioneel): codes uit ISO/IEC 27005 tabel A.11;
- **gevolg bij ontbreken**: wat er operationeel en bestuurlijk gebeurt als de maatregel ontbreekt, zonder context.
  Dit is bewust geen risico: een risico is contextafhankelijk en heeft een inschatting (kans en impact).
  Die inschatting hoort bij de concrete inkoop, niet bij de normregel. Daarom staat hier ook geen generieke kans of impact;
- **PvE-tekst**: alleen bij kaders voor de opdrachtnemer, als WAT-eis (D2 leverancier of D3 product of dienst);
- **status**: `leeg`, `concept` of `beoordeeld`. De build weigert `beoordeeld` zonder BIV, dreigingen en gevolg bij ontbreken.

Daarnaast per normregel de **werking**: hoe de maatregel het gevolg voorkomt of beperkt, zonder generieke inschatting van risicoreductie.
