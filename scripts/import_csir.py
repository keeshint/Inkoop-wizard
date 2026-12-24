"""Leest de maatregelen uit hoofdstuk 2 (par. 2.2 tot en met 2.10) van de CSIR 3.4 en schrijft bronnen/CSIR.yaml.

CSIR: Cybersecurity Implementatierichtlijn Objecten, Rijkswaterstaat en Het Waterschapshuis, versie 3.4 (14 september 2021).
De CSIR is een richtlijn en geen wettelijke eis. Paragraaf 2.1 (fysieke toegang tot het object) staat er niet in: die
gaat over het gebouw van de eigenaar en verwijst naar de VRKI.

Gebruik: python scripts/import_csir.py csir-3.4.pdf
Vereist pdftotext (poppler). Per maatregel: nummer, letterlijke tekst, paragraaf en weerstandsniveaus.
"""
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGEL = re.compile(r"^\s*([A-Z]{2}[a-z]?\d{1,2}|Tme\d{1,2})\s+(\S.*)$")
KRUISJES = re.compile(r"\s+X(?:\s+X){0,3}\s*$")
KOP = re.compile(r"^\s*(\d\.\d{1,2}(?:\.\d)?)\s+(Maatregelen .*|[A-Z][\w ]+)$")
RUIS = re.compile(r"Cybersecurity Implementatie Richtlijn\s*$|^\s*\d{1,3}\s*$|^\s*1\s+2\s+3\s+4\s*$|^\s*No\.\s+Vereiste|Weerstandsniveau\s*$")


def lees(pdf):
    tekst = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    regels, pagina = [], []
    for n, p in enumerate(tekst.split("\f"), 1):
        for r in p.split("\n"):
            regels.append(r)
            pagina.append(n)
    start = next(i for i, r in enumerate(regels) if re.match(r"^2\.2\s+Maatregelen logische toegang\s*$", r))
    eind = next(i for i, r in enumerate(regels) if i > start and re.match(r"^\s*Bijlage CSR 1\b", r, re.I))
    items, par, huidig, tabel = [], "", None, 0
    for r, blz in zip(regels[start:eind], pagina[start:eind]):
        kop = KOP.match(r)
        if kop and "..." not in r:
            if kop[2].startswith("Maatregelen"):
                par = f"{kop[1]} {kop[2]}"
            huidig = None
            continue
        if RUIS.search(r):
            if "Weerstandsniveau" in r:
                huidig, tabel = None, tabel + 1       # een nieuwe tabel begint
            continue
        if not r.strip():
            continue
        m = REGEL.match(r)
        x = KRUISJES.search(r)
        if m:
            plek = [i for i, c in enumerate(r) if c == "X" and x and i >= x.start()]
            huidig = {"code": m[1].replace("Tme", "TMe"), "par": par, "tabel": (blz, tabel), "regels": [KRUISJES.sub("", m[2]).strip()], "x": plek}
            items.append(huidig)
        elif huidig:
            huidig["regels"].append(r.strip())
    # kolom van een kruisje: vergelijk met de dichtstbijzijnde rij in dezelfde tabel op dezelfde pagina die alle vier de kruisjes heeft
    vol = [i for i, it in enumerate(items) if len(it["x"]) == 4]
    for i, it in enumerate(items):
        if len(it["x"]) == 4:
            it["wn"] = [1, 2, 3, 4]
        else:
            ref = items[min(vol, key=lambda j: (items[j]["tabel"] != it["tabel"], abs(j - i)))]["x"]
            it["wn"] = sorted({min(range(4), key=lambda k: abs(ref[k] - p)) + 1 for p in it["x"]})
    return items


def main():
    items = lees(Path(sys.argv[1]))
    codes = [it["code"] for it in items]
    dubbel = {c for c in codes if codes.count(c) > 1}
    if dubbel == {"MM1"}:           # de CSIR 3.4 gebruikt MM1 twee keer in par. 2.6; de tweede staat bij Procedures en Organisatie
        [it for it in items if it["code"] == "MM1"][1]["code"] = "MM1 (procedures en organisatie)"
    elif dubbel:
        sys.exit(f"dubbele nummers: {sorted(dubbel)}")
    uit = []
    for it in items:
        t = re.sub(r"\s+", " ", " ".join(it["regels"])).strip()
        t = re.sub(r"\s+([.,;:])", r"\1", t)
        t = re.sub(r"(\w)- (?!en\b|of\b|en/of\b)(\w)", r"\1-\2", t).replace("/- ", "/-")     # koppelteken aan het eind van een regel
        if not it["wn"]:
            print("zonder weerstandsniveau:", it["code"], t[:80])
        d = {"id": f"CSIR:{it['code'].replace(' (procedures en organisatie)', '-procedures')}", "vindplaats": it["code"], "hoofdstuk": it["par"], "tekst": t}
        if it["wn"]:
            d["toelichting"] = "Weerstandsniveau volgens de CSIR: " + ", ".join(map(str, it["wn"])) + "."
        uit.append(d)
    kader = {"code": "CSIR", "naam": "Cybersecurity Implementatierichtlijn Objecten (CSIR)", "soort": "beleid",
             "publicatie": "Rijkswaterstaat en Het Waterschapshuis, versie 3.4, 14 september 2021 (op het voorblad: definitief concept). "
                           "Richtlijn voor operationele technologie (OT); geen wettelijke eis.",
             "selectie": "paragraaf 2.2 tot en met 2.10", "volledig": True}
    with open(ROOT / "bronnen" / "CSIR.yaml", "w", encoding="utf-8") as f:
        f.write("# Maatregelen uit de CSIR 3.4, letterlijk overgenomen met scripts/import_csir.py.\n"
                "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md).\n")
        yaml.safe_dump({"kader": kader, "items": uit}, f, allow_unicode=True, sort_keys=False, width=110)
    print(len(uit), "maatregelen")


if __name__ == "__main__":
    main()
