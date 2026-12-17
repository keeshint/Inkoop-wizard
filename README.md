# Inkoop-wizard

Open set niet-functionele eisen voor veilig inkopen door de overheid, met een wizard die per inkoop de passende eisen selecteert.

> **Status: concept.** De eisen in deze repository zijn voorbeelden en nog niet vastgesteld.

## Waarom open

Overheden huren nu telkens opnieuw kennis in om een eigen eisenlijst samen te stellen. Een gedeelde, openbare set maakt zichtbaar waar elke eis vandaan komt, wie hem heeft voorgesteld en waarom hij is gewijzigd. Iedere overheidsorganisatie kan verbeteringen voorstellen vanuit de eigen praktijk.

## Wat de wizard doet

De wizard ondersteunt stap 1 (initiatief en behoefte) en stap 2 (voorbereiden en selecteren) van een inkoop. Na contractering gebruiken organisaties hun eigen tooling voor contract- en leveranciersmanagement.

Op basis van drie intakevragen (persoonsgegevens, risiconiveau, soort dienst) toont de wizard alleen de eisen die van toepassing zijn, ingedeeld naar:

| Domein | Betekenis | Waar de eis terechtkomt |
|---|---|---|
| D1 | Eigen organisatie | Interne maatregel, niet in de aanbesteding |
| D2 | Leverancier als organisatie | Contract of verwerkersovereenkomst |
| D3 | Product of dienst | Programma van eisen |

De wizard vervangt de eigen risicoanalyse niet.

## Opbouw

```
eisen/<kennisdomein>/<ID>.yaml   één bestand per eis
vragen/intake.yaml               de intakevragen
schema/                          JSON-schema's waaraan elke eis moet voldoen
scripts/build.py                 controleert alles en bouwt docs/data/
docs/index.html                  de wizard (GitHub Pages)
.github/ISSUE_TEMPLATE/          formulieren voor voorstellen
.github/workflows/               automatische controle en publicatie
```

Een eis ziet er zo uit:

```yaml
id: PRIV-D2-003
titel: Melden van inbreuken in verband met persoonsgegevens
domein: D2
kennisdomein: privacy
fase: [2]
eis: De leverancier meldt een inbreuk ... binnen een contractueel vastgelegde termijn ...
vraag: Binnen welke termijn meldt u een inbreuk ...?
bronnen:
  - kader: AVG
    vindplaats: art. 33 lid 2
van_toepassing:
  persoonsgegevens: [basis, bijzonder]
status: concept
```

Het veld `van_toepassing` bepaalt wanneer een eis geldt. Een ontbrekend veld betekent: altijd. Zo krijgt een eenvoudige inkoop met laag risico minder eisen dan een kritieke dienst met bijzondere persoonsgegevens.

## Bijdragen

Zie [CONTRIBUTING.md](CONTRIBUTING.md). Kort: via **Issues** kun je zonder Git-kennis een nieuwe eis of een wijziging voorstellen. In de wizard staat bij elke eis een link "Wijziging voorstellen".

## Lokaal werken

```bash
pip install -r scripts/requirements.txt
python scripts/build.py
open docs/index.html
```

Het build-script controleert elke eis tegen het schema, op dubbele codes en op de koppeling tussen code, bestandsnaam en domein. Bij een fout stopt het met een melding.

## Publicatie

Bij elke wijziging op `main` controleert GitHub Actions de eisen en publiceert de wizard op GitHub Pages. Eenmalig instellen: **Settings > Pages > Source: GitHub Actions**.

## Beheer

Wie eisen vaststelt en voorstellen samenvoegt, is nog niet besloten. Voorstel in bespreking:

- **Eigenaar** stelt periodiek een versie vast, zodat een aanbesteding naar een vaste versie kan verwijzen.
- **Beheerder** onderhoudt de repository en verwerkt voorstellen.
- **Redactieraad** met vertegenwoordigers uit Rijk, gemeenten, provincies en waterschappen beoordeelt inhoudelijke wijzigingen.

## Licentie

- **Code** (wizardpagina, build-script, schema's, workflow): [EUPL-1.2](LICENSE)
- **Inhoud** (eisen en vragen in `eisen/` en `vragen/`): [CC BY 4.0](LICENSE-inhoud)

Bij hergebruik van de eisen: vermeld de bron en geef aan of je iets hebt gewijzigd.
