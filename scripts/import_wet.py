"""Leest Nederlandse wet- en regelgeving uit de officiële pdf (Staatsblad of Staatscourant) en schrijft bronnen/<CODE>.yaml.

Gebruik:
  curl -L -o stb-2026-187.pdf https://zoek.officielebekendmakingen.nl/stb-2026-187.pdf
  python scripts/import_wet.py Cbw stb-2026-187.pdf
  python scripts/import_wet.py Cbb stb-2026-189.pdf
  python scripts/import_wet.py Cbr stcrt-2026-27679.pdf

Structuur: hoofdstuk, paragraaf, artikel, lid, onderdeel (a.), subonderdeel (1°.).
Id's: <CODE>:21, <CODE>:21-lid-3, <CODE>:21-lid-3-sub-a, <CODE>:21-lid-3-sub-a-1.
Artikelen die alleen andere regelgeving wijzigen (titel begint met "wijziging"), worden als één tekstblok opgenomen.
De tekst wordt letterlijk overgenomen; alleen afbrekingen aan het regeleinde worden hersteld.
"""
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KADERS = {
    "Cbw": ("Cyberbeveiligingswet", "wet", "Staatsblad 2026, 187 (Wet van 8 juli 2026)"),
    "Cbb": ("Cyberbeveiligingsbesluit", "amvb", "Staatsblad 2026, 189"),
    "Cbr": ("Cyberbeveiligingsregeling sector overheid", "regeling", "Staatscourant 2026, 27679 (Regeling van 3 juli 2026)"),
}
# de paginavoet kan met het paginanummer beginnen: "1   Staatscourant 2026 nr. 27679    5 augustus 2026"
VOET = re.compile(r"^\s*(\d{1,3}\s+)?(Staatsblad|Staatscourant) \d{4}\s+(nr\.\s*)?\d+.*$")
HFD = re.compile(r"^\s*HOOFDSTUK (\d+[A-Za-z]?)\.?\s+(.*)$")
PAR = re.compile(r"^\s*(?:§|Paragraaf)\s*(\d+(?:\.\d+)*)\.?\s*(.*)$")
ART = re.compile(r"^\s*Artikel (\d+[a-z]?(?:\.\d+)?)\s*(\(.*)?$")
LID = re.compile(r"^\s{0,6}(\d{1,2})\.\s+(\S.*)$")
OND = re.compile(r"^\s{0,6}([a-z]{1,2})\.\s+(\S.*)$")
SUB = re.compile(r"^\s{0,8}(\d{1,2})°\.?\s+(\S.*)$")
EINDE = re.compile(r"^\s*(Lasten en bevelen|Deze regeling zal met de toelichting|Gegeven te )")


def regels(pdf):
    t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    uit = []
    for r in t.replace("\f", "\n").split("\n"):
        if VOET.match(r) or re.fullmatch(r"\s*\d{1,3}\s*", r):
            continue
        uit.append(r.rstrip())
    return uit


def woordenlijst(lines):
    return {w.lower().strip(".,;:()’'«»") for r in lines for w in r.split()[:-1]}


def herstel(tekst, woorden):
    def kies(m):
        a, b = m.group(1), m.group(2)
        if re.fullmatch(r"(en|of|tot|en/of)", b):
            return f"{a}- {b}"
        if re.fullmatch(r"(en|of)", a):
            # "netwerken en-\ndiensten": weglatingsstreepje hoort bij het volgende woord
            return f"{a} -{b}"
        heel_b = re.match(r"[\wà-ÿ]+", b)
        heel_b = heel_b.group(0) if heel_b else b
        met, zonder = f"{a}-{heel_b}".lower(), f"{a}{heel_b}".lower()
        if met in woorden and zonder not in woorden:
            return f"{a}-{b}"
        if zonder in woorden and met not in woorden:
            return f"{a}{b}"
        if not b[:1].islower() or len(re.sub(r"\W", "", a)) == 1 or a.isupper():
            return f"{a}-{b}"
        return f"{a}{b}"
    return re.sub(r"(\S+)-\n\s*(\S+)", kies, tekst)


def samenvoegen(blok, woorden):
    t = "\n".join(x.strip() for x in blok if x.strip())
    t = herstel(t, woorden)
    return re.sub(r"\s+", " ", t).strip()


def ontleed(code, pdf):
    L = regels(pdf)
    woorden = woordenlijst(L)
    start = next(i for i, r in enumerate(L) if ART.match(r) or HFD.match(r))
    eind = next((i for i, r in enumerate(L) if i > start and EINDE.match(r)), len(L))
    L = L[start:eind]
    items, hfd, par = [], None, None
    art = None

    def volgnummer(nr):
        m_ = re.match(r"(\d+)([a-z]?)", nr)
        return (int(m_.group(1)), m_.group(2))
    i = 0
    while i < len(L):
        r = L[i]
        # binnen een wijzigingsartikel staan geciteerde artikelen en paragrafen van andere regelingen:
        # die horen bij de tekst, tenzij het volgende artikel van deze regeling begint (hoger nummer)
        if art is not None and art["wijziging"]:
            ma = ART.match(r)
            if not (ma and volgnummer(ma.group(1)) > volgnummer(art["nr"]) and (ma.group(2) or "").startswith("(")) and not HFD.match(r):
                art["regels"].append(r)
                i += 1
                continue
        m = HFD.match(r)
        if m:
            titel = m.group(2).strip()
            while titel.endswith("-") or (i + 1 < len(L) and L[i + 1].strip() and L[i + 1].strip().isupper() and not ART.match(L[i + 1])):
                i += 1
                titel = (titel[:-1] if titel.endswith("-") else titel + " ") + L[i].strip()
            titel = titel.capitalize()
            for afk in ("ENISA", "CSIRT", "NIS2", "BIO2", "ISO", "NBIV", "AIVD", "MIVD", "EU"):
                titel = re.sub(rf"\b{afk.lower()}\b", afk, titel)
            hfd = f"{m.group(1)}. {titel}"
            par = None
            i += 1
            continue
        m = PAR.match(r)
        if m and not ART.match(r):
            titel = m.group(2).strip()
            # een paragraaftitel kan over meer regels lopen: tot de eerste lege regel of het volgende artikel
            while i + 1 < len(L) and L[i + 1].strip() and not ART.match(L[i + 1]) and not HFD.match(L[i + 1]):
                i += 1
                titel = (titel[:-1] if titel.endswith("-") else titel + " ") + L[i].strip()
            par = f"§ {m.group(1)} {titel.strip('()').strip()}".strip()
            i += 1
            continue
        m = ART.match(r)
        if m:
            nr, titel = m.group(1), (m.group(2) or "").strip()
            while titel.startswith("(") and titel.count("(") > titel.count(")") and i + 1 < len(L):
                i += 1
                titel = (titel[:-1] if titel.endswith("-") else titel + " ") + L[i].strip()
            titel = titel[1:-1].strip() if titel.startswith("(") and titel.endswith(")") else titel
            art = {"nr": nr, "titel": titel, "hfd": hfd, "par": par, "regels": [],
                   "wijziging": titel.lower().startswith(("wijziging", "intrekking"))}
            items.append(art)
            i += 1
            continue
        if art is not None:
            art["regels"].append(r)
        i += 1
    uit = []
    for a in items:
        aid = f"{code}:{a['nr']}"
        wijziging = a["wijziging"]
        basis = {"id": aid, "vindplaats": f"art. {a['nr']}", "titel": a["titel"]}
        if a["hfd"]:
            basis["hoofdstuk"] = a["hfd"] + (f" ({a['par']})" if a["par"] else "")
        if wijziging:
            basis["tekst"] = samenvoegen(a["regels"], woorden)
            uit.append(basis)
            continue
        # lid / onderdeel / subonderdeel
        stukken, cur = [], {"niveau": "art", "nr": None, "regels": []}
        lid = ond = None
        verwacht_lid = 1
        for r in a["regels"]:
            ml, mo, ms = LID.match(r), OND.match(r), SUB.match(r)
            if ml and int(ml.group(1)) == verwacht_lid:
                lid, ond = ml.group(1), None
                verwacht_lid += 1
                cur = {"niveau": "lid", "lid": lid, "regels": [ml.group(2)]}
                stukken.append(cur)
            elif mo and (ond is None and mo.group(1) == "a" or ond and len(mo.group(1)) == len(ond) and ord(mo.group(1)[-1]) == ord(ond[-1]) + 1):
                ond = mo.group(1)
                cur = {"niveau": "ond", "lid": lid, "ond": ond, "regels": [mo.group(2)]}
                stukken.append(cur)
            elif ms and ond:
                cur = {"niveau": "sub", "lid": lid, "ond": ond, "sub": ms.group(1), "regels": [ms.group(2)]}
                stukken.append(cur)
            else:
                cur["regels"].append(r)
                if cur["niveau"] == "art" and cur not in stukken:
                    stukken.insert(0, cur)
        art_tekst = [s for s in stukken if s["niveau"] == "art"]
        if art_tekst:
            t = samenvoegen(art_tekst[0]["regels"], woorden)
            if t:
                basis["tekst"] = t
        uit.append(basis)
        for s in stukken:
            if s["niveau"] == "art":
                continue
            lidpad = f"-lid-{s['lid']}" if s.get("lid") else ""
            if s["niveau"] == "lid":
                uit.append({"id": f"{aid}{lidpad}", "vindplaats": f"art. {a['nr']} lid {s['lid']}", "ouder": aid,
                            "tekst": samenvoegen(s["regels"], woorden)})
            elif s["niveau"] == "ond":
                ouder = f"{aid}{lidpad}"
                uit.append({"id": f"{ouder}-sub-{s['ond']}", "vindplaats": f"art. {a['nr']}{' lid ' + s['lid'] if s.get('lid') else ''} sub {s['ond']}",
                            "ouder": ouder, "tekst": samenvoegen(s["regels"], woorden)})
            else:
                ouder = f"{aid}{lidpad}-sub-{s['ond']}"
                uit.append({"id": f"{ouder}-{s['sub']}", "vindplaats": f"art. {a['nr']}{' lid ' + s['lid'] if s.get('lid') else ''} sub {s['ond']} onder {s['sub']}°",
                            "ouder": ouder, "tekst": samenvoegen(s["regels"], woorden)})
    dubbel = [x for x in {it["id"] for it in uit} if sum(1 for it in uit if it["id"] == x) > 1]
    if dubbel:
        raise SystemExit(f"Dubbele id's: {sorted(dubbel)}")
    return uit


class Gevouwen(str):
    pass


yaml.add_representer(Gevouwen, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style=">"))


def schrijf(code, items, pad):
    naam, soort, publicatie = KADERS[code]
    for it in items:
        if "tekst" in it and len(it["tekst"]) > 80:
            it["tekst"] = Gevouwen(it["tekst"])
    data = {"kader": {"code": code, "naam": naam, "soort": soort, "publicatie": publicatie, "volledig": True}, "items": items}
    kop = (f"# {naam}, volledig overgenomen uit {publicatie}, gemaakt met scripts/import_wet.py.\n"
           "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md). Bijlagen zijn niet opgenomen.\n")
    pad.write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")


if __name__ == "__main__":
    code, pdf = sys.argv[1], Path(sys.argv[2])
    items = ontleed(code, pdf)
    schrijf(code, items, ROOT / "bronnen" / f"{code}.yaml")
    n_art = sum(1 for x in items if "ouder" not in x)
    print(f"{code}: {n_art} artikelen, {len(items)} normregels geschreven naar bronnen/{code}.yaml")
