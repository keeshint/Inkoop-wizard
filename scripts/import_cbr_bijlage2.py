"""Leest bijlage 2 (impactniveaus decentrale overheden) van de Cyberbeveiligingsregeling sector overheid
(Stcrt. 2026, 27679) uit de officiële pdf en schrijft model/impacttabel.yaml.

Gebruik: python scripts/import_cbr_bijlage2.py <stcrt-2026-27679.pdf>

De celteksten worden letterlijk overgenomen; alleen afbrekingen aan het regeleinde worden hersteld en de
opsommingstekens worden als "•" weergegeven. Voetnootcijfers in de eerste kolom (RPO, RTO, ABDO, ABRO)
worden weggelaten. Een lege cel betekent dat de regeling voor dat niveau niets invult.
"""
import re
import sys
from pathlib import Path

import pdfplumber
import yaml

ROOT = Path(__file__).resolve().parent.parent
KOLOMMEN = [119, 174, 225, 281, 341, 409, 482, 558]
NIVEAUS = ["zeer_laag", "laag", "middel", "hoog", "zeer_hoog"]
PAGINAS = [4, 5, 6, 7, 8]  # 0-geteld: pagina 5 t/m 9 van de Staatscourant


def rijgrenzen(p):
    ys = {round(l["top"]) for l in p.lines if abs(l["top"] - l["bottom"]) < 1 and l["x0"] < 125 and l["x1"] > 550}
    for r in p.rects:
        if r["x0"] < 125 and r["x1"] > 550:
            ys.update({round(r["top"]), round(r["bottom"])})
    ys = sorted(y for y in ys if y < 790) + [792]
    return ys


WOORDEN = set()


def celtekst(woorden):
    regels = {}
    for w in sorted(woorden, key=lambda w: (round(w["top"]), w["x0"])):
        regels.setdefault(round(w["top"] / 2), []).append(w)
    lijnen = [" ".join(w["text"] for w in sorted(ws, key=lambda w: w["x0"])) for _, ws in sorted(regels.items())]
    t = ""
    for l in lijnen:
        l = l.replace("(cid:129)", "•").replace("\u00ad", "-")
        if not t:
            t = l
        elif t.endswith("-") and l[:1].islower() and not re.search(r"(^|\s)(en|of)-$", t) and not re.match(r"(en|of)\b", l):
            voor = re.search(r"(\w+)-$", t).group(1)
            na = re.match(r"\w+", l).group(0)
            if (voor + na).lower() in WOORDEN or (voor + "-" + na).lower() not in WOORDEN and not re.match(r"^(niet|media|visa)$", voor.lower()):
                t = t[:-1] + l
            else:
                t += l
        elif l.startswith("•"):
            t += "\n" + l
        else:
            t += " " + l
    return t.strip()


def lees(pdfpad):
    pdf = pdfplumber.open(pdfpad)
    rijen = []
    for pn in PAGINAS:
        p = pdf.pages[pn]
        ys = rijgrenzen(p)
        for a, b in zip(ys, ys[1:]):
            teksten = []
            for x0, x1 in zip(KOLOMMEN, KOLOMMEN[1:]):
                cel = p.crop((x0 - 1, a, x1 - 0.5, b), strict=False)
                # voetnootcijfers (kleiner lettertype) weglaten
                woorden = [w for w in cel.extract_words(extra_attrs=["size"]) if w["size"] >= 6]
                teksten.append(celtekst(woorden))
            if not any(teksten) or teksten[0].startswith(("Impactniveau", "BIJLAGE")) or re.match(r"^\d", teksten[0]) \
                    or teksten[0].startswith("Recovery Poin"):  # voetnoten onder de tabel
                continue
            rijen.append(teksten)
    return rijen


def main(pdfpad):
    pdf = pdfplumber.open(pdfpad)
    for pn in PAGINAS:
        WOORDEN.update(w.lower() for w in re.findall(r"[\w-]+", pdf.pages[pn].extract_text() or ""))
    rijen = lees(pdfpad)
    uit = []
    for t in rijen:
        categorie = re.sub(r"\s+", " ", t[0]).replace(" )", ")")
        uit.append({"categorie": categorie, "omschrijving": t[1],
                    "niveaus": {n: t[2 + i] for i, n in enumerate(NIVEAUS) if t[2 + i]}})
    data = {"bron": "Cyberbeveiligingsregeling sector overheid, bijlage 2 (Impactniveaus decentrale overheden), "
                    "Stcrt. 2026, 27679 (regeling van 3 juli 2026)",
            "toepassing": "Art. 4, derde lid: een netwerk- en informatiesysteem van een decentrale overheid is cruciaal "
                          "bij impactniveau 'hoog' of 'zeer hoog'. Volgens de toelichting bepaalt de hoogst "
                          "geclassificeerde categorie het niveau.",
            "categorieen": uit}
    kop = "# Letterlijk overgenomen uit de officiële pdf met scripts/import_cbr_bijlage2.py. Niet met de hand wijzigen.\n"
    (ROOT / "model" / "impacttabel.yaml").write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"{len(uit)} categorieën geschreven naar model/impacttabel.yaml")


if __name__ == "__main__":
    main(sys.argv[1])
