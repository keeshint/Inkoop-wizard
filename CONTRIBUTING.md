# Bijdragen aan de Inkoop-wizard

## Zonder Git-kennis

1. Ga naar **Issues > New issue**.
2. Kies **Nieuwe eis voorstellen** of **Bestaande eis wijzigen**.
3. Vul het formulier in. Geef vooral de bron en je praktijkervaring.

Vanuit de wizard opent de link "Wijziging voorstellen" het formulier met de code van de eis al ingevuld.

## Met Git

1. Maak een branch.
2. Voeg een YAML-bestand toe of wijzig er een in `eisen/<kennisdomein>/`. De bestandsnaam is gelijk aan het `id`.
3. Draai `python scripts/build.py` en los eventuele fouten op.
4. Open een pull request en verwijs naar het bijbehorende issue.

## Schrijfregels voor eisen

- **WAT, niet HOE.** Beschrijf de uitkomst. "De leverancier levert alle gegevens in een open formaat aan" in plaats van een specifiek product of certificaat voor te schrijven.
- **Juiste domein.** Een maatregel van de eigen organisatie (D1) gaat niet naar de leverancier. Eis niet dat een leverancier "voldoet aan de BIO2": de BIO2 is het kader van de overheidsorganisatie zelf.
- **Bron verplicht.** Elke eis verwijst naar wet, artikel of maatregel. Bij BIO2-verwijzingen de vastgestelde BIO2-tekst als bron gebruiken.
- **Proportioneel.** Gebruik `van_toepassing` om aan te geven bij welk risiconiveau of welke soort dienst een eis geldt.
- **Geen normtekst kopiëren.** Verwijs naar ISO-normen met het nummer; de tekst zelf is auteursrechtelijk beschermd.

## Codes

`KENNISDOMEIN-DOMEIN-NUMMER`, bijvoorbeeld `PRIV-D2-003`.

| Kennisdomein | Prefix |
|---|---|
| privacy | PRIV |
| cybersecurity | CYB |
| continuiteit | CONT |
| architectuur | ARCH |
| veilig-inkopen | INK |
| ai | AI |

Een vervallen eis krijgt `status: vervallen` en blijft bestaan, zodat oude verwijzingen herleidbaar blijven. Codes worden niet hergebruikt.
