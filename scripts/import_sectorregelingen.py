"""Leest de zorgplichtartikelen uit de sectorregelingen bij de Cbw (Staatscourant, html) en schrijft bronnen/<CODE>.yaml.

Gebruik (per regeling):
  curl -L -o 24093.html https://zoek.officielebekendmakingen.nl/stcrt-2026-24093.html
  python scripts/import_sectorregelingen.py RegIenW 24093.html
Alleen de artikelen over de zorgplicht worden overgenomen, letterlijk, per artikel en per lid. De criteria voor significante
incidenten staan er niet in: die gaan over de eigen meldplicht en niet over eisen aan een leverancier.
"""
import html
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KADERS = {
    "RegIenW": ("Cyberbeveiligingsregeling IenW", "Staatscourant 2026, 24093 (Regeling van 3 juli 2026)", ["6", "7", "8", "10", "11", "12", "13"]),
    "RegKGG": ("Regeling cyberbeveiliging en weerbaarheid kritieke entiteiten energiesector", "Staatscourant 2026, 22078 (Regeling van 27 juni 2026)", ["42", "43", "44", "45"]),
    "RegEZK": ("Regeling cyberbeveiliging EZK", "Staatscourant 2026, 25627", ["3", "4", "5", "6"]),
    "RegLVVN": ("Regeling cyberbeveiliging LVVN", "Staatscourant 2026, 25478", ["3", "4", "5", "6"]),
    "RegZorg": ("Cyberbeveiligingsregeling voor de zorg", "Staatscourant 2026, 28763 (Regeling van 12 augustus 2026)", ["2.1"]),
}
KOP = re.compile(r"^ ?(?:Artikel) (\d+(?:\.\d+)?)\.?(?: (.*))?$")


def platte_tekst(pad):
    s = Path(pad).read_text(encoding="utf-8")
    s = re.sub(r"(?s)<(script|style).*?</\1>", "", s)
    s = re.sub(r"</t[dh]>", " | ", s)
    s = re.sub(r"</(tr|p|h\d|li|div)>|<br ?/?>", "\n", s)
    t = html.unescape(re.sub(r"<[^>]+>", "", s))
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).split("\n")


def ontleed(code, pad):
    L = platte_tekst(pad)
    start = next(i for i, r in enumerate(L) if r.strip().lower() in ("besluit:", "besluiten:"))
    eind = next(i for i, r in enumerate(L) if i > start and r.strip().startswith("TOELICHTING"))
    L = L[start:eind]
    uit = []
    for nr in KADERS[code][2]:
        i = next(k for k, r in enumerate(L) if (m := KOP.match(r)) and m.group(1) == nr)
        titel = (KOP.match(L[i]).group(2) or "").strip()
        i += 1
        # een titel kan over meer regels lopen: de tekst van het artikel begint met een hoofdletter of een lidnummer
        while titel.count("(") > titel.count(")") or re.search(r"(-|\ben|\bvan)$", titel):
            titel += " " + L[i].strip()
            i += 1
        titel = titel.strip("() ")
        blok = []
        while i < len(L) and not KOP.match(L[i]) and not re.match(r"^ ?(HOOFDSTUK|Hoofdstuk|Paragraaf|§)", L[i]):
            blok.append(L[i].strip())
            i += 1
        aid = f"{code}:{nr}"
        art = {"id": aid, "vindplaats": f"art. {nr}", "titel": titel[:1].upper() + titel[1:]}
        leden, verwacht, kop = [], 1, []
        for r in blok:
            m = re.match(r"^(\d{1,2})\. (.*)$", r)
            if m and int(m.group(1)) == verwacht:
                leden.append([m.group(1), [m.group(2)]])
                verwacht += 1
            else:
                (leden[-1][1] if leden else kop).append(r)
        if " ".join(kop).strip():
            art["tekst"] = " ".join(" ".join(kop).split())
        uit.append(art)
        for n, x in leden:
            uit.append({"id": f"{aid}-lid-{n}", "vindplaats": f"art. {nr} lid {n}", "ouder": aid, "tekst": " ".join(" ".join(x).split())})
    return uit


if __name__ == "__main__":
    code, pad = sys.argv[1], sys.argv[2]
    naam, publicatie, _ = KADERS[code]
    items = ontleed(code, pad)
    data = {"kader": {"code": code, "naam": naam, "soort": "regeling", "publicatie": publicatie, "selectie": "de artikelen over de zorgplicht"}, "items": items}
    kop = (f"# {naam}: alleen de zorgplichtartikelen, uit {publicatie}, gemaakt met scripts/import_sectorregelingen.py.\n"
           "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md).\n")
    (ROOT / "bronnen" / f"{code}.yaml").write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    print(f"{code}: {len(items)} normregels")
