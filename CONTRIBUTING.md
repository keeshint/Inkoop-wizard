# Bijdragen aan de Inkoop-wizard

> Issues en pull requests zijn openbaar. Deel geen vertrouwelijke informatie, zoals gegevens over een lopende aanbesteding, incidenten bij een leverancier of persoonsgegevens.

## Zonder Git-kennis

1. Ga naar **Issues > New issue**.
2. Kies **Nieuwe eis voorstellen** of **Bestaande eis wijzigen**.
3. Vul het formulier in. Geef vooral de bron en je praktijkervaring.

Vanuit de wizard opent de link "Wijziging voorstellen" het formulier met de code van de eis al ingevuld.

## Met Git

1. Maak een branch.
2. Pas een bestand aan of voeg er een toe (zie hieronder).
3. Verhoog bij een publicatie het nummer in `model/versie.yaml`. Draai daarna `python scripts/build.py` en `python scripts/test_ondergrens.py` en los eventuele fouten op.
4. Open een pull request en verwijs naar het bijbehorende issue. De controle moet slagen voordat de wijziging kan worden samengevoegd.

### Waar staat wat

| Wat | Bestand |
|---|---|
| Een eis | `eisen/<categorie>/<id>.yaml` |
| Een artikel of maatregel (alleen via import of verwijzing, zie hieronder) | `bronnen/<kader>.yaml` |
| Duiding van een normregel (BIV, dreigingen, gevolg, PvE) | `duiding/<kader>.yaml` |
| Dreigingen | `model/dreigingen.yaml` |
| Een vraag in de wizard | `vragen/<n>-<stap>.yaml` |
| Wanneer een eis geldt | `regels/activatie.yaml` |

Een nieuwe vraag die een eis activeert, krijgt een regel in `regels/activatie.yaml`.

## Normteksten: niet wijzigen

`bronnen/` bevat de normen zelf, letterlijk uit de officiële publicatie. Daarvoor geldt:

- **Nooit met de hand aanpassen**, ook niet bij een tikfout of een onduidelijke formulering. De norm is de norm.
- Een fout of verbetering in een norm gaat als **wijzigingsverzoek naar de beheerder van die norm** (bijvoorbeeld CIP voor de BIO2, NBIV voor de ABRO). Na publicatie van de nieuwe versie wordt die opnieuw geïmporteerd.
- Volledige kaders (BIO2, ABRO 2026) worden alleen gevuld door de importscripts in `scripts/`.
- Bij een kader dat nog niet volledig is opgenomen, mag een verwijzing (artikelnummer) worden toegevoegd zodat een eis ernaar kan verwijzen. Neem daarbij geen eigen tekst op als normtekst.
- Onze eigen lezing (BIV, dreigingen, gevolg, werking, PvE-tekst) hoort in `duiding/`, niet in `bronnen/`.

## Schrijfregels voor eisen

- **WAT, niet HOE.** Beschrijf de uitkomst, niet een specifiek product of certificaat.
- **Juiste domein.** Een maatregel van de eigen organisatie (D1) gaat niet naar de leverancier. Eis niet dat een leverancier "voldoet aan de BIO2": de BIO2 is het kader van de overheidsorganisatie zelf.
- **Bron verplicht.** Elke eis verwijst naar minimaal één bron. Bij BIO2-verwijzingen alleen de officiële versie gebruiken: de Staatscourant (Stcrt. 2026, 7416).
- **Proportioneel.** Gebruik `activatie` en `van_toepassing` (soort dienst, minimaal belangniveau) om aan te geven wanneer een eis geldt.
- **Samenvoegen, niet stapelen.** Bestaat er al een eis over het onderwerp, voeg dan de norm als bron toe. Vraagt de norm meer, gebruik dan `aanvullingen`. Maak alleen een nieuwe eis voor een nieuw onderwerp.
- **Geen wettelijke plicht herhalen.** Heeft de leverancier een plicht al uit de wet, maak er dan alleen een eis van als de opdrachtgever iets extra's of een bewijsstuk nodig heeft.
- **Verschil per niveau.** Verschilt de eis per belangniveau, zet dat dan in `per_niveau`; de wizard toont alleen de tekst van het gekozen niveau.
- **Geen eigen normen.** Staat een getal of termijn niet in de aangehaalde bron, gebruik dan een invulveld: `{veld:termijn}` in de tekst en onder `invulvelden` het id, een label en een voorbeeld.
- **Verificatie per niveau.** Geef voor `n1` (belangniveau laag), `n2` (midden) en `n3` (hoog) aan hoe de eis wordt aangetoond.

## Codes

Eisen: `<domein>[.<cluster>].<nummer>`, bijvoorbeeld `D1.03`, `D2.MIN.04`, `D3.P.04`. De code begint altijd met het domein.

Bronnen: `<kader>:<vindplaats>`, bijvoorbeeld `BIO2:5.19.01`, `AVG:28-lid-3-sub-g`, `ABRO2026:4.3.11`.

Een vervallen eis krijgt `status: vervallen` en blijft bestaan, zodat oude verwijzingen herleidbaar blijven. Codes worden niet hergebruikt.
