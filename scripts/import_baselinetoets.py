"""Leest de impactaspecten uit de Generieke Baselinetoets BIO2 (versie 3.3, definitief, 22 december 2026,
gemaakt voor het CIP) en schrijft model/baselinetoets.yaml.

Gebruik: python scripts/import_baselinetoets.py <baselinetoets.xlsx>

Per aspect: de beoordelingsvraag, de omschrijving per niveau (tabblad "1. IMPACT"), of het aspect meetelt
voor de score (aspect 21 is informatief), de BIV-eigenschappen waaraan het aspect bijdraagt (formules van het
impactprofiel op tabblad "3. RESULTAAT") en het nummer van de categorie in bijlage 2 van de
Cyberbeveiligingsregeling (model/impacttabel.yaml), die dezelfde volgorde heeft.
"""
import re
import sys
from pathlib import Path

import openpyxl
import yaml

ROOT = Path(__file__).resolve().parent.parent
NIVEAUS = ["zeer_laag", "laag", "middel", "hoog", "zeer_hoog"]


def biv_rijen(wb):
    ws = wb["3. RESULTAAT"]
    uit = {}
    for cel, letter in (("C42", "B"), ("C43", "I"), ("C44", "V")):
        f = ws[cel].value or ""
        uit[letter] = {int(r) for r in re.findall(r"'1\. IMPACT'!J(\d+)", f)}
    return uit


def main(pad):
    wb_f = openpyxl.load_workbook(pad)
    wb = openpyxl.load_workbook(pad, data_only=True)
    ws = wb["1. IMPACT"]
    biv = biv_rijen(wb_f)
    schoon = lambda v: re.sub(r"[ \t]*\n[ \t]*", " ", str(v)).strip() if v not in (None, "") else ""
    aspecten = []
    for rij in range(5, 26):
        nr = int(ws.cell(rij, 1).value)
        aspect = schoon(ws.cell(rij, 2).value)
        informatief = "informatief" in aspect.lower()
        aspect = re.sub(r"\s*\[informatief.*\]$", "", aspect)
        aspecten.append({
            "nr": nr,
            "aspect": aspect,
            "vraag": schoon(ws.cell(rij, 3).value),
            # een enkele regelovergang is opmaak in de cel; een witregel (bij voorbeelden) blijft staan
            "niveaus": {n: re.sub(r"(?<!\n)\n(?!\n)", " ", str(ws.cell(rij, 4 + i).value).strip()) for i, n in enumerate(NIVEAUS)},
            "telt_mee": not informatief,
            "biv": [l for l in "BIV" if rij in biv[l]],
            "bijlage2": nr,
        })
    data = {
        "bron": "Generieke Baselinetoets BIO2, versie 3.3 (definitief, 22 december 2026), tabblad 1. IMPACT",
        "werkwijze": "Basis: de hoogste impactscore over de meetellende aspecten bepaalt het belang; de kans staat vast op 3 "
                     "(Midden). Kans x impact geeft het risiconiveau; vanaf 10 (Hoog) is een aanvullende risicoanalyse vereist.",
        "aspecten": aspecten,
    }
    kop = "# Overgenomen uit de Generieke Baselinetoets BIO2 3.3 met scripts/import_baselinetoets.py. Niet met de hand wijzigen.\n"
    (ROOT / "model" / "baselinetoets.yaml").write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"{len(aspecten)} aspecten geschreven naar model/baselinetoets.yaml")


if __name__ == "__main__":
    main(sys.argv[1])
