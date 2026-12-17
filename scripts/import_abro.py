"""Leest de ABRO 2026 uit de Staatscourant en schrijft bronnen/ABRO2026.yaml.

Gebruik:
  curl -L -o abro2026.pdf https://zoek.officielebekendmakingen.nl/stcrt-2025-42214.pdf
  python scripts/import_abro.py abro2026.pdf
Vereist pdftotext (poppler). Leest per ABRO-eis de tekst en de kolommen TBB 4 / DV, TBB 3 / Stg. C,
TBB 2 / Stg. G en TBB 1 / Stg. ZG uit de tabellen van hoofdstuk 1 tot en met 5.
"""
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
NIVEAUS = ["tbb4", "tbb3", "tbb2", "tbb1"]


def lees_tabellen(tekst):
    L = tekst.split("\n")
    RID = re.compile(r"^\s{1,10}(\d\.\d{1,2}\.\d{1,2})\s{2,}(\S.*)$")
    RPAR = re.compile(r"^\s{1,10}(\d\.\d{1,2})\s{2,}(\S.*)$")
    RHFD = re.compile(r"Hoofdstuk (\d): (.+)$")
    kol = None; tcol = 0; rows = []; cur = None; par = None; hfd = None; inzone = False
    for i, ln in enumerate(L):
        if "Afkortingen en begrippen" in ln and i > 1500:
            break
        m = RHFD.search(ln)
        if m:
            hfd = (m.group(1), m.group(2).strip()); continue
        if "TBB 4 /" in ln and "TBB 1 /" in ln:
            kol = [ln.index("TBB 4"), ln.index("TBB 3"), ln.index("TBB 2"), ln.index("TBB 1")]
            tcol = ln.index("ABRO eis"); inzone = True; continue
        if not inzone or kol is None:
            continue
        if "Staatscourant 2025 nr" in ln or ln.strip().startswith(("eis nr", "DV")):
            continue
        links, rechts = ln[:kol[0] - 3], ln[kol[0] - 3:]
        m = RID.match(links)
        if m:
            cur = {"id": m.group(1), "par": par, "hfd": hfd, "regels": [m.group(2).rstrip()], "kol": [False] * 4}
            rows.append(cur)
        else:
            mp = RPAR.match(links)
            if mp and "•" not in rechts:
                par = (mp.group(1), mp.group(2).strip()); cur = None; continue
            inspring = len(links) - len(links.lstrip())
            if links.strip() and inspring < tcol - 3:
                inzone = False; cur = None; continue
            if cur and links.strip():
                cur["regels"].append(links.strip())
        if cur:
            for j, ch in enumerate(rechts):
                if ch == "•":
                    x = j + kol[0] - 3
                    cur["kol"][min(range(4), key=lambda t: abs(kol[t] + 3 - x))] = True
    uit = []
    for r in rows:
        t = " ".join(r["regels"])
        t = re.sub(r"(\w)- (?!(?:en|of|tot|en/of)\b)([a-zà-ÿ])", r"\1\2", t)  # afbreking midden in een woord; "in- en uitgang" blijft staan
        t = re.sub(r"(\w)- ([A-Z])", r"\1-\2", t)        # samenstelling met hoofdletter
        uit.append({"id": r["id"], "hoofdstuk": r["hfd"], "paragraaf": r["par"],
                    "tekst": re.sub(r"\s+", " ", t).strip(),
                    **{n: r["kol"][k] for k, n in enumerate(NIVEAUS)}})
    return uit


class Gevouwen(str):
    pass


yaml.add_representer(Gevouwen, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style=">"))


def schrijf(eisen, pad):
    pars = {}
    for e in eisen:
        p = e["paragraaf"]
        pars.setdefault(p[0], {"titel": p[1], "hoofdstuk": f"{e['hoofdstuk'][0]}. {e['hoofdstuk'][1]}", "niv": set()})
        pars[p[0]]["niv"].update(n for n in NIVEAUS if e[n])
    items = []
    for pid, p in pars.items():
        items.append({"id": f"ABRO2026:{pid}", "vindplaats": f"§{pid}", "titel": p["titel"], "hoofdstuk": p["hoofdstuk"],
                      "niveaus": [n for n in NIVEAUS if n in p["niv"]]})
        for e in [x for x in eisen if x["paragraaf"][0] == pid]:
            items.append({"id": f"ABRO2026:{e['id']}", "vindplaats": f"§{e['id']}", "ouder": f"ABRO2026:{pid}",
                          "tekst": Gevouwen(e["tekst"]), "niveaus": [n for n in NIVEAUS if e[n]]})
    data = {"kader": {"code": "ABRO2026", "naam": "Algemene Beveiligingseisen voor Rijksoverheidsopdrachten 2026",
                      "soort": "regeling", "publicatie": "Staatscourant 2025 nr. 42214 (9 december 2025)",
                      "volledig": True},
            "items": items}
    kop = ("# ABRO 2026, volledig uit de Staatscourant (2025 nr. 42214), gemaakt met scripts/import_abro.py.\n"
           "# niveaus: tbb4 = Dep. VERTROUWELIJK, tbb3 = Stg. CONFIDENTIEEL, tbb2 = Stg. GEHEIM, tbb1 = Stg. ZEER GEHEIM.\n")
    pad.write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100, default_flow_style=None), encoding="utf-8")
    return len(pars), len(eisen)


if __name__ == "__main__":
    bron = Path(sys.argv[1])
    tekst = subprocess.run(["pdftotext", "-layout", str(bron), "-"], capture_output=True, text=True, check=True).stdout \
        if bron.suffix == ".pdf" else bron.read_text(encoding="utf-8")
    p, e = schrijf(lees_tabellen(tekst), ROOT / "bronnen" / "ABRO2026.yaml")
    print(f"ABRO 2026: {p} paragrafen en {e} eisen geschreven naar bronnen/ABRO2026.yaml")
