"""Leest deel 2 van de BIO2 (overheidsmaatregelen) uit de officiële Staatscourant-publicatie en schrijft bronnen/BIO2.yaml.

Alleen de Staatscourant-versie is de officiële versie (Stcrt. 2026, 7416). De Cyberbeveiligingsregeling
sector overheid (Stcrt. 2026, 27679) verwijst naar deze publicatie.

Gebruik:
  curl -L -o stcrt-2026-7416.pdf https://zoek.officielebekendmakingen.nl/stcrt-2026-7416.pdf
  python scripts/import_bio2.py stcrt-2026-7416.pdf
Vereist pdftotext (poppler) en pdfplumber. Per overheidsmaatregel: nummer, tekst, de bijbehorende
beheersmaatregel uit NEN-EN-ISO/IEC 27002:2022 (alleen het nummer) en of de maatregel buiten de
reikwijdte van de Cbw valt (in de Staatscourant dikgedrukt; in de losse CIP-pdf grijs gemarkeerd).
"""
import re
import subprocess
import sys
from pathlib import Path

import pdfplumber
import yaml

ROOT = Path(__file__).resolve().parent.parent
RID = re.compile(r"^\s{0,8}(\d\.\d\d\.\d\d)\s{2,}(\S.*)$")
VOET = re.compile(r"Staatscourant \d{4} nr\. \d+")
GRIJS = "(0.82745, 0.82745, 0.82745)"
HOOFDSTUK = {"5": "5. Organisatorische beheersmaatregelen", "6": "6. Mensgerichte beheersmaatregelen",
             "7": "7. Fysieke beheersmaatregelen", "8": "8. Technologische beheersmaatregelen"}


ONBESLIST = []


def herstel_afbreking(tekst, woorden):
    """Een streepje aan het eind van een regel is een afbreking of een echt koppelteken.
    Beslissing: zoals hetzelfde woord elders in de BIO2 midden in een regel staat; anders vaste regels."""
    def kies(m):
        a, b = m.group(1), m.group(2)
        if re.fullmatch(r"(en|of|tot|en/of)", b.split()[0] if b else ""):
            return f"{a}- {b}"                                   # "bestuurs- en", "SIEM- en/of"
        heel_a = re.search(r"(\S+)$", a).group(1)
        heel_b = re.match(r"[\wà-ÿ]+", b).group(0)
        met, zonder = f"{heel_a}-{heel_b}".lower(), f"{heel_a}{heel_b}".lower()
        if met in woorden and zonder not in woorden:
            return f"{a}-{b}"
        if zonder in woorden and met not in woorden:
            return f"{a}{b}"
        if "-" in heel_a.strip("-") or not heel_a[-1].isalpha() or len(re.sub(r"\W", "", heel_a)) == 1 or heel_a.isupper():
            return f"{a}-{b}"                                     # "(P&C)-cycli", "I-bewustzijn", "BIO-overheidsmaatregelen"
        if heel_b[0].isupper():
            return f"{a}-{b}"
        ONBESLIST.append(f"{heel_a}- {heel_b}")
        return f"{a}{b}"                                          # gewone afbreking
    return re.sub(r"(\S+)- (\S+)", kies, tekst)


def lees(pdf):
    tekst = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    # woorden zoals ze midden in een regel staan, als referentie voor afbrekingen
    woorden = {w.lower().strip(".,;:()’'") for regel in tekst.split("\n") for w in regel.split()[:-1]}
    paginas = tekst.split("\f")
    start = next(i for i, p in enumerate(paginas) if "DEEL 2 BIO–OVERHEIDSMAATREGELEN" in p)
    maatregelen, cur = [], None
    for p in paginas[start:]:
        regels = p.split("\n")
        # paginanummer en tabelkop weglaten
        regels = [r for r in regels if not re.fullmatch(r"\s*\d{1,3}\s*", r) and not VOET.search(r)]
        for r in regels:
            if re.match(r"\s*Overheidsmaatregel-\s+Overheidsmaatregel\s*$", r) or re.fullmatch(r"\s*nummer\s*", r):
                continue
            m = RID.match(r)
            if m:
                cur = {"id": m.group(1), "regels": [m.group(2).rstrip()]}
                maatregelen.append(cur)
            elif cur is not None:
                cur["regels"].append(r.strip())
        if cur is not None:
            cur["regels"].append("")          # paginagrens: als lege regel, wordt hieronder opgeschoond
    uit = []
    for m in maatregelen:
        alineas, huidig = [], []
        for r in m["regels"] + [""]:
            if not r:
                if huidig:
                    alineas.append(huidig); huidig = []
                continue
            huidig.append(r)
        # een alinea die over een paginagrens loopt: weer samenvoegen als de vorige niet op een punt eindigt
        samen = []
        for a in alineas:
            if samen and not re.search(r"[.:;]$", samen[-1][-1]) and not a[0].startswith("•"):
                samen[-1].extend(a)
            else:
                samen.append(a)
        blokken = []
        for a in samen:
            stuk = []
            for r in a:
                if r.startswith("•"):
                    stuk.append("• " + r.lstrip("• ").strip())
                elif stuk and stuk[-1].startswith("• "):
                    stuk[-1] += " " + r
                elif stuk:
                    stuk[-1] += " " + r
                else:
                    stuk.append(r)
            blokken.append("\n".join(stuk))
        tekst = "\n\n".join(blokken)
        tekst = herstel_afbreking(tekst, woorden)
        tekst = re.sub(r"[ \t]+", " ", tekst).strip()
        uit.append({"id": m["id"], "tekst": tekst})
    return uit


def buiten_cbw(pdf):
    """Maatregelen buiten de reikwijdte van de Cbw: dikgedrukt nummer (Staatscourant) of grijs vlak (CIP-pdf)."""
    ids = set()
    with pdfplumber.open(str(pdf)) as p:
        for pg in p.pages:
            vakken = [r for r in pg.rects if r.get("fill") and str(r.get("non_stroking_color")) == GRIJS]
            for w in pg.extract_words(extra_attrs=["fontname"]):
                if not re.fullmatch(r"\d\.\d\d\.\d\d", w["text"]) or w["x0"] > 140:
                    continue
                if "bold" in w["fontname"].lower():
                    ids.add(w["text"])
                elif any(v["top"] - 2 <= w["top"] <= v["bottom"] and v["x0"] - 2 <= w["x0"] <= v["x1"] for v in vakken):
                    ids.add(w["text"])
    return ids


class Gevouwen(str):
    pass


yaml.add_representer(Gevouwen, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|" if "\n" in s else ">"))


def iso(mid):
    a, b, _ = mid.split(".")
    return f"{a}.{int(b)}"


def schrijf(maatregelen, buiten_cbw, pad):
    items, gezien = [], set()
    for m in maatregelen:
        i = iso(m["id"])
        if i not in gezien:
            gezien.add(i)
            items.append({"id": f"BIO2:{i}", "vindplaats": i, "titel": f"Beheersmaatregel {i} (NEN-EN-ISO/IEC 27002:2022)",
                          "hoofdstuk": HOOFDSTUK[i[0]]})
        t = m["tekst"]
        status = ("vervallen" if t.rstrip(".") == "Vervallen" else "geen" if t.startswith("Geen overheidsmaatregel")
                  else "verplaatst" if re.match(r"(Verplaatst naar|Zie overheidsmaatregel) \d\.\d\d\.\d\d\.?$", t) else "actief")
        it = {"id": f"BIO2:{m['id']}", "vindplaats": m["id"], "ouder": f"BIO2:{i}", "status": status, "tekst": Gevouwen(t)}
        if m["id"] in buiten_cbw:
            it["cbw"] = False
        items.append(it)
    data = {"kader": {"code": "BIO2", "naam": "Baseline Informatiebeveiliging Overheid 2", "soort": "norm",
                      "publicatie": "Staatscourant 2026, nr. 7416 (2 maart 2026): BIO2 versie 1.3 definitief (9 januari 2026), deel 2 overheidsmaatregelen. Titel en tekst van de beheersmaatregelen staan in NEN-EN-ISO/IEC 27002:2022.", "volledig": True},
            "items": items}
    kop = ("# BIO2 v1.3 deel 2, volledig overgenomen uit de Staatscourant (Stcrt. 2026, 7416), gemaakt met scripts/import_bio2.py.\n"
           "# status: actief, geen (geen overheidsmaatregel; ISO 27002 implementatierichtlijn geldt), verplaatst of vervallen.\n"
           "# cbw: false = dikgedrukt in de Staatscourant, valt niet onder de reikwijdte van de Cbw (verplichtende zelfregulering).\n")
    pad.write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    return sum(1 for x in items if "ouder" in x), len(gezien)


if __name__ == "__main__":
    pdf = Path(sys.argv[1])
    m = lees(pdf)
    n, c = schrijf(m, buiten_cbw(pdf), ROOT / "bronnen" / "BIO2.yaml")
    print(f"BIO2: {n} overheidsmaatregelen bij {c} beheersmaatregelen geschreven naar bronnen/BIO2.yaml")
