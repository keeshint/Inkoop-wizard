"""Leest korte besluiten (open standaarden en Kaderbesluit ABRO) (officielebekendmakingen.nl, html) en schrijft bronnen/<CODE>.yaml.

Gebruik:
  curl -L -o instr.html https://zoek.officielebekendmakingen.nl/stcrt-2008-837.html
  curl -L -o hsts.html https://zoek.officielebekendmakingen.nl/stb-2023-179.html
  curl -L -o abro.html https://zoek.officielebekendmakingen.nl/stcrt-2025-39538.html
  python scripts/import_openstandaarden.py KaderABRO abro.html
  python scripts/import_openstandaarden.py InstructieICT instr.html
  python scripts/import_openstandaarden.py BesluitHTTPS hsts.html
De tekst wordt letterlijk overgenomen, per lid of onderdeel.
"""
import html
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KADERS = {   # code: (naam, soort, publicatie, artikelen)
    "InstructieICT": ("Instructie rijksdienst bij aanschaf ICT-diensten of ICT-producten", "regeling",
                      "Staatscourant 2008, 837 (nr. 227 van 21 november 2008)", ["3"]),
    "BesluitHTTPS": ("Besluit beveiligde verbinding met overheidswebsites en -webapplicaties", "amvb",
                     "Staatsblad 2023, 179 (Besluit van 11 mei 2023, in werking sinds 1 juli 2023)", ["2"]),
    "KaderABRO": ("Kaderbesluit ABRO Rijksdienst", "regeling",
                  "Staatscourant 2025, 39538 (Besluit van 1 december 2025, in werking sinds 1 januari 2026; toepassing uiterlijk 2 jaar later)", ["3"]),
}


def regels(pad):
    s = Path(pad).read_text(encoding="utf-8", errors="ignore")
    s = re.sub(r"(?s)<(script|style).*?</\1>", "", s)
    s = re.sub(r"</(p|h\d|li|div)>|<br ?/?>", "\n", re.sub(r"\s+", " ", s))
    t = html.unescape(re.sub(r"<[^>]+>", "", s)).split("\n")
    return [re.sub(r"[ \u00a0]+", " ", r).strip() for r in t if r.strip("  ")]


def main(code, pad):
    naam, soort, publicatie, artikelen = KADERS[code]
    L = regels(pad)
    items = []
    for nr in artikelen:
        # de inhoudsopgave noemt dezelfde koppen en de toelichting ook; het artikel zelf is de eerste kop die door tekst wordt gevolgd
        kop = re.compile(rf"^Artikel {nr}(?:\.| \()\s*(.+?)\)?$")
        i = min(k for k, r in enumerate(L) if kop.match(r) and not re.match(r"(Artikel |§)", L[k + 1]))
        titel = kop.match(L[i]).group(1)
        art = {"id": f"{code}:{nr}", "vindplaats": f"art. {nr}", "titel": titel[:1].upper() + titel[1:]}
        items.append(art)
        doel = art
        for r in L[i + 1:]:
            if re.match(r"^(Artikel \d|Toelichting|TOELICHTING)", r):
                break
            m = re.match(r"^(\d|[a-z])\.\s*(.+)$", r)
            if m:
                soortdeel = "lid" if m.group(1).isdigit() else "sub"
                doel = {"id": f"{art['id']}-{soortdeel}-{m.group(1)}", "vindplaats": f"art. {nr} {soortdeel} {m.group(1)}",
                        "ouder": art["id"], "tekst": m.group(2)}
                items.append(doel)
            else:
                doel["tekst"] = (doel.get("tekst", "") + " " + r).strip()
    data = {"kader": {"code": code, "naam": naam, "soort": soort, "publicatie": publicatie,
                      "selectie": "artikel " + " en ".join(artikelen)}, "items": items}
    (ROOT / "bronnen" / f"{code}.yaml").write_text(
        f"# {naam}: alleen artikel {', '.join(artikelen)}, gemaakt met scripts/import_openstandaarden.py.\n"
        "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md).\n"
        + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    print(f"{code}: {len(items)} normregels")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
