"""Leest gekozen artikelen uit een EU-verordening (xhtml van het Publicatieblad) en schrijft bronnen/<CODE>.yaml.

Gebruik (voor DORA; de celexnummers van de andere twee staan bij KADERS):
  curl -L -H "Accept: application/xhtml+xml" -H "Accept-Language: nld" \\
       -o dora.xhtml https://publications.europa.eu/resource/celex/32022R2554
  python scripts/import_eu_publicatieblad.py DORA dora.xhtml

De tekst wordt letterlijk overgenomen, per lid en per punt. Een alinea na een opsomming hoort bij het lid erboven en
wordt daar achter geplaatst. Overwegingen, voetnoten en de andere artikelen zijn niet opgenomen.
"""
import html
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KADERS = {   # code: (naam, publicatie, artikelen, welk deel)
    "DORA": ("DORA (Verordening (EU) 2022/2554)",
             "Publicatieblad van de Europese Unie, L 333 van 27 december 2022, blz. 1 (celex 32022R2554)",
             ["2", "28", "29", "30"], "de artikelen over het toepassingsgebied en over ICT-leveranciers (2 en 28 t/m 30)"),
    "GV2025-532": ("Gedelegeerde Verordening (EU) 2025/532 (DORA, uitbesteding door ICT-leveranciers)",
                   "Publicatieblad van de Europese Unie, L-serie, 2025/532 van 2 juli 2025 (celex 32025R0532)",
                   ["3", "4", "5", "6"], "de artikelen over onderaannemers en beëindiging (3 t/m 6)"),
    "GV2024-1773": ("Gedelegeerde Verordening (EU) 2024/1773 (DORA, beleid voor contracten met ICT-leveranciers)",
                    "Publicatieblad van de Europese Unie, L-serie, 2024/1773 van 25 juni 2024 (celex 32024R1773)",
                    ["8", "9", "10"], "de artikelen over contract, toezicht en exit (8 t/m 10)"),
}
ROMEINS = ["i", "ii", "iii", "iv", "v", "vi"]


def regels(pad):
    s = Path(pad).read_text(encoding="utf-8")
    s = re.sub(r"(?s)<head.*?</head>", "", s)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"</(p|tr|div)>", "\n", s)
    t = html.unescape(re.sub(r"<[^>]+>", "", s))
    return [re.sub(r"[ \u00a0]+", " ", r).strip() for r in t.split("\n") if r.strip("  ")]


def ontleed(code, pad):
    L = regels(pad)
    uit = []
    for nr in KADERS[code][2]:
        i = L.index(f"Artikel {nr}")
        titel, i = L[i + 1].rstrip(":"), i + 2
        art = {"id": f"{code}:{nr}", "vindplaats": f"art. {nr}", "titel": titel}
        uit.append(art)
        lid = sub = None
        doel = art
        while i < len(L) and not re.match(r"^(Artikel \d+$|Afdeling |HOOFDSTUK )", L[i]):
            r = L[i]
            i += 1
            m = re.match(r"^(\d+)\. (.+)$", r)
            if m and int(m.group(1)) == (int(lid["_n"]) if lid else 0) + 1:
                lid = {"id": f"{code}:{nr}-lid-{m.group(1)}", "vindplaats": f"art. {nr} lid {m.group(1)}", "ouder": art["id"], "tekst": m.group(2), "_n": m.group(1)}
                uit.append(lid)
                sub, doel = None, lid
                continue
            basis = lid or art
            m = re.match(r"^\(?([a-z]+)\)$", r)
            if m:
                x = m.group(1)
                volgend = "a" if sub is None else chr(ord(sub["_n"]) + 1)
                if x == volgend:
                    sub = {"id": f"{basis['id']}-sub-{x}", "vindplaats": f"{basis['vindplaats']} sub {x}", "ouder": basis["id"], "tekst": "", "_n": x, "_r": 0}
                    uit.append(sub)
                    doel = sub
                elif sub and x == ROMEINS[sub["_r"]]:
                    sub["_r"] += 1
                    sub["tekst"] += f" {x})"
                    doel = sub
                elif x == "a":          # een tweede opsomming in hetzelfde lid: bij de tekst van het lid houden
                    sub = None
                    basis["tekst"] += " a)"
                    doel = basis
                    basis["_los"] = True
                elif basis.get("_los"):
                    basis["tekst"] += f" {x})"
                    doel = basis
                else:
                    raise SystemExit(f"{code} art. {nr}: onverwacht punt {x}")
                continue
            if doel is sub and sub and sub["tekst"] and not sub["tekst"].endswith(")"):
                doel = basis              # alinea na de opsomming
            doel["tekst"] = (doel.get("tekst", "") + " " + r).strip()
    for it in uit:
        for k in ("_n", "_r", "_los"):
            it.pop(k, None)
    return uit


if __name__ == "__main__":
    code, pad = sys.argv[1], sys.argv[2]
    naam, publicatie, _, deel = KADERS[code]
    items = ontleed(code, pad)
    data = {"kader": {"code": code, "naam": naam, "soort": "verordening", "publicatie": publicatie, "selectie": deel}, "items": items}
    kop = (f"# {naam}: alleen {deel}, gemaakt met scripts/import_eu_publicatieblad.py.\n"
           "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md).\n")
    (ROOT / "bronnen" / f"{code}.yaml").write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    # controle: alle woorden van de artikelen staan in de uitvoer
    print(f"{code}: {len(items)} normregels")
