"""Leest de Archiefwet 2026, het Archiefbesluit 2026 en de Archiefregeling 2026 uit de rtf van wetten.overheid.nl.

De geconsolideerde tekst is gebruikt en niet het Staatsblad, omdat de wet na de publicatie al is gewijzigd (artikel 1.2).
Van de regeling zijn hoofdstuk 5 en 6 weggelaten: die gaan over gebouwen, dozen en papier.

Gebruik: python scripts/import_archief.py Archiefwet|Archiefbesluit|Archiefregeling <bestand.rtf>
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KADERS = {
    "Archiefwet": ("Archiefwet 2026", "wet", "Staatsblad 2026, 149; geldend vanaf 1 januari 2027 (Stb. 2026, 375)", "BWBR0052739", None),
    "Archiefbesluit": ("Archiefbesluit 2026", "amvb", "Besluit van 23 september 2026; geldend vanaf 1 januari 2027 (Stb. 2026, 375)", "BWBR0053211", None),
    "Archiefregeling": ("Archiefregeling 2026", "regeling", "Regeling van 6 november 2026, nr. 66162536; geldend vanaf 1 januari 2027", "BWBR0053431", {"5", "6"}),
}


def tekst(pad):
    s = pad.read_text(encoding="cp1252")
    s = re.sub(r"\\u(-?\d+)\\'..", lambda m: chr(int(m[1]) % 65536), s)
    s = re.sub(r"\\'([0-9a-f]{2})", lambda m: bytes([int(m[1], 16)]).decode("cp1252", "replace"), s)
    s = re.sub(r"\{\\fonttbl.*?\}\}", "", s).replace("\\~", " ")
    s = re.sub(r"\\pard\b", "", s)
    s = re.sub(r"\\(par|line)\b ?", "\n", s)
    s = re.sub(r"\\tab\b ?", " ", s)
    s = re.sub(r"\\[a-z]+-?\d* ?", "", s)
    s = re.sub(r"[{}]", "", s)
    return [re.sub(r"\s+", " ", r).strip() for r in s.split("\n") if r.strip()]


def ontleed(code, regels, weg):
    items, hfd, par, art, lid, ond, cur, wijziging = [], "", "", None, "", "", None, False

    def nieuw(pad, vind, t, ouder=None, titel=None):
        d = {"id": f"{code}:{pad}", "vindplaats": vind}
        if titel:
            d["titel"] = titel
            d["hoofdstuk"] = hfd + (f" ({par})" if par else "")
        if ouder:
            d["ouder"] = f"{code}:{ouder}"
        if t:
            d["tekst"] = t
        items.append(d)
        return d
    for r in regels:
        if re.match(r"(Lasten en bevelen|Deze regeling zal met de toelichting|Bijlage \d)", r):
            break
        m = re.match(r"Hoofdstuk (\d+)\. (.*)", r)
        if m:
            hfd, par, art, cur = f"{m[1]}. {m[2]}", "", None, None
            continue
        if not hfd or (weg and hfd.split(".")[0] in weg):
            continue
        m = re.match(r"§ (\d+\.\d+)\. (.*)", r)
        if m:
            par, cur = f"§ {m[1]} {m[2]}", None
            continue
        m = re.match(r"Artikel (\d+\.\d+[a-z]?)\. ?(.*)", r)
        if m and not (wijziging and not m[1].startswith("11.") and not m[1].startswith("12.")):
            art, lid, ond = m[1], "", ""
            wijziging = m[1].startswith("11.") and code == "Archiefwet"
            cur = nieuw(art, f"art. {art}", "", titel=m[2])
            continue
        if cur is None:
            continue
        ml, mo, ms = re.match(r"(\d{1,2}[a-z]?)\.\s?(\D.*)", r), re.match(r"([a-z])\.\s?(.*)", r), re.match(r"(\d)°\.\s?(.*)", r)
        if wijziging or not (ml or mo or ms):
            cur["tekst"] = (cur.get("tekst", "") + " " + r.lstrip("* ")).strip()
        elif ms and ond:
            o = art + (f"-lid-{lid}" if lid else "") + f"-sub-{ond}"
            nieuw(f"{o}-{ms[1]}", f"art. {art}{' lid ' + lid if lid else ''} sub {ond} onder {ms[1]}°", ms[2], o)
        elif ml:
            lid, ond = ml[1], ""
            cur = nieuw(f"{art}-lid-{lid}", f"art. {art} lid {lid}", ml[2], art)
        elif art == "1.1":              # onderdelen binnen een begripsbepaling horen bij het artikel
            cur["tekst"] += f" {r}"
        else:
            o, ond = art + (f"-lid-{lid}" if lid else ""), mo[1]
            nieuw(f"{o}-sub-{ond}", f"art. {art}{' lid ' + lid if lid else ''} sub {ond}", mo[2], o)
    return items


def main():
    code, pad = sys.argv[1], Path(sys.argv[2])
    naam, soort, publicatie, bwb, weg = KADERS[code]
    items = ontleed(code, tekst(pad), weg)
    ids = [i["id"] for i in items]
    dubbel = {i for i in ids if ids.count(i) > 1}
    if dubbel:
        sys.exit(f"dubbele id's: {sorted(dubbel)}")
    kader = {"code": code, "naam": naam, "soort": soort, "publicatie": f"{publicatie}. Tekst: wetten.overheid.nl, {bwb}, geraadpleegd op 24 december 2026."}
    if weg:
        kader["selectie"] = "zonder hoofdstuk 5 en 6 (gebouwen en materialen) en de bijlagen"
    kader["volledig"] = True
    kop = f"# {naam}, letterlijk overgenomen met scripts/import_archief.py.\n# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md).\n"
    (ROOT / "bronnen" / f"{code}.yaml").write_text(kop + yaml.safe_dump({"kader": kader, "items": items}, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(code, sum("ouder" not in i for i in items), "artikelen,", len(items), "normregels")


if __name__ == "__main__":
    main()
