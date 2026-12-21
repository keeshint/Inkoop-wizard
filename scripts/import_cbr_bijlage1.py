"""Leest bijlage 1 (te beschermen belangen centrale overheden) van de Cyberbeveiligingsregeling sector overheid
(Stcrt. 2026, 27679) uit de officiële pdf en schrijft model/tbbtabel.yaml.

Gebruik: python scripts/import_cbr_bijlage1.py <stcrt-2026-27679.pdf>

De celteksten worden letterlijk overgenomen; alleen afbrekingen aan het regeleinde worden hersteld. Voetnootcijfers
worden weggelaten. Een lege cel betekent dat de regeling voor dat niveau niets invult.
"""
import re
import sys
from pathlib import Path

import pdfplumber
import yaml

import import_cbr_bijlage2 as b2

ROOT = Path(__file__).resolve().parent.parent
KOLOMMEN = [119, 218.5, 270.5, 340.5, 410, 479.5, 558]
NIVEAUS = ["geen", "tbb4", "tbb3", "tbb2", "tbb1"]
PAGINA = 3  # 0-geteld: pagina 4 van de Staatscourant


def main(pdfpad):
    p = pdfplumber.open(pdfpad).pages[PAGINA]
    ys = sorted({round(l["top"]) for l in p.lines if abs(l["top"] - l["bottom"]) < 1 and l["x0"] < 125 and 550 < l["x1"] < 570})
    b2.WOORDEN.clear()   # geen afbreekstreepjes uit de tabel zelf als woord zien
    uit = []
    for a, b in zip(ys[1:], ys[2:]):   # de eerste rij is de kop
        cellen = []
        for x0, x1 in zip(KOLOMMEN, KOLOMMEN[1:]):
            woorden = [w for w in p.crop((x0, a, x1, b), strict=False).extract_words(extra_attrs=["size"]) if w["size"] >= 6]
            t = re.sub(r"\s+", " ", b2.celtekst(woorden)).replace(" )", ")")
            t = re.sub(r"(?<=[A-Z]{4})I- EEL\b", "IEEL", t)      # CONFIDENTI-EEL is een afbreking
            cellen.append(re.sub(r"(?<=NATO)- (?=[A-Z])", "-", t))  # NATO-CONFIDENTIAL houdt het streepje
        uit.append({"categorie": cellen[0], "niveaus": {n: c for n, c in zip(NIVEAUS, cellen[1:]) if c}})
    data = {"bron": "Cyberbeveiligingsregeling sector overheid, bijlage 1 (Te beschermen belangen centrale overheden), "
                    "Stcrt. 2026, 27679 (regeling van 3 juli 2026)",
            "toepassing": "Art. 4, tweede lid: een netwerk- en informatiesysteem van een essentiële entiteit in de subsector centrale "
                          "overheden is cruciaal bij een te beschermen belang op niveau 1, 2 of 3. Volgens de toelichting geldt de "
                          "categorie met de hoogste impact.",
            "categorieen": uit}
    kop = "# Letterlijk overgenomen uit de officiële pdf met scripts/import_cbr_bijlage1.py. Niet met de hand wijzigen.\n"
    (ROOT / "model" / "tbbtabel.yaml").write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"{len(uit)} categorieën geschreven naar model/tbbtabel.yaml")


if __name__ == "__main__":
    main(sys.argv[1])
