"""Leest een EU-verordening uit het Publicatieblad (L-serie, pdf) en schrijft bronnen/<CODE>.yaml.

Gebruik:
  curl -L -H "Accept: application/pdf" -H "Accept-Language: nld" \\
       -o uv2024-2690.pdf https://publications.europa.eu/resource/celex/32024R2690
  python scripts/import_eu.py UV2024-2690 uv2024-2690.pdf

Opgenomen: de artikelen en de bijlage(n). Niet opgenomen: de overwegingen en de voetnoten.
Id's artikelen: <CODE>:3, <CODE>:3-lid-1, <CODE>:3-lid-1-sub-a, <CODE>:3-lid-1-sub-a-ii.
Id's bijlage:   <CODE>:Bijlage-5 (titel), <CODE>:Bijlage-5.1 (titel), <CODE>:Bijlage-5.1.4,
                <CODE>:Bijlage-5.1.4-sub-d, <CODE>:Bijlage-9.1.1-sub-b-ii.
De tekst wordt letterlijk overgenomen; alleen afbrekingen aan het regeleinde worden hersteld.
Een alinea na een opsomming hoort bij het lid of punt erboven en wordt daar achter geplaatst.
"""
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KADERS = {
    "UV2024-2690": ("Uitvoeringsverordening (EU) 2024/2690", "verordening",
                    "Publicatieblad van de Europese Unie, L-serie, 2024/2690 van 18 oktober 2024 "
                    "(Uitvoeringsverordening (EU) 2024/2690 van de Commissie van 17 oktober 2024)"),
}
KOP = re.compile(r"^\s*(\d+/\d+\s+ELI:|ELI: http\S+\s+\d+/\d+\s*$|PB L van \d|NL\s+PB L van \d)")
ART = re.compile(r"^\s*Artikel (\d+)\s*$")
BIJLAGE = re.compile(r"^\s*BIJLAGE( [IVX]+)?\s*$")
VOETNOOT = re.compile(r"^\s{0,10}\((\d+)\)\s+\S")
ROMEINS = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"}


def regels(pdf):
    """Regels zonder kop- en voetregels en voetnoten, met inspringing genormaliseerd per pagina."""
    t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    uit, voetnoten = [], set()
    for pagina in t.split("\f"):
        L = [r for r in pagina.splitlines() if not KOP.match(r)]
        # voetnoten onderaan de pagina weghalen
        schoon, in_noot = [], False
        for r in L:
            m = VOETNOOT.match(r)
            if m and not re.match(r"^\s*\(\d+\)\s+(Met|De|Een|Het|In|Om|Bij|Voor|Op|Overeenkomstig|Gezien|Aangezien)\b", r) \
                    and re.search(r"(PB L|ELI:|Verordening|Richtlijn|Besluit|Aanbeveling|Uitvoeringsverordening|blz\.)", r + " "):
                in_noot = True
                voetnoten.add(m.group(1))
                continue
            if in_noot:
                if not r.strip():
                    in_noot = False
                continue
            schoon.append(r)
        niet_leeg = [r for r in schoon if r.strip()]
        basis = min((len(r) - len(r.lstrip()) for r in niet_leeg), default=0)
        uit.extend(r[basis:] if r.strip() else "" for r in schoon)
    return uit, voetnoten


def inspring(r):
    return len(r) - len(r.lstrip())


MARKER = re.compile(r"^(\d+(?:\.\d+)*)\.\s+(\S.*)$|^([a-z]{1,4})\)\s+(\S.*)$")


def eenheden(L):
    """Groepeert regels tot eenheden: (soort, nummer, inspringing, tekst).
    soort: 'nr' (1. of 1.1.1.), 'sub' (a)), 'rom' (ii)), 'alinea' (tekst zonder nummer)."""
    uit = []
    laatste_letter_insp = None
    leeg = False
    for r in L:
        if not r.strip():
            leeg = True
            continue
        na_leeg, leeg = leeg, False
        s = r.strip()
        ins = inspring(r)
        m = MARKER.match(s)
        if m and m.group(1):
            uit.append(["nr", m.group(1), ins, m.group(2)])
            laatste_letter_insp = None
            continue
        if m and m.group(3):
            tok = m.group(3)
            if tok in ROMEINS and laatste_letter_insp is not None and ins > laatste_letter_insp + 2:
                uit.append(["rom", tok, ins, m.group(4)])
                continue
            if len(tok) == 1:
                uit.append(["sub", tok, ins, m.group(4)])
                laatste_letter_insp = ins
                continue
        if uit:
            vorige = uit[-1]
            if na_leeg and re.search(r"[.:;)]$", vorige[3]) and s[:1].isupper():
                # nieuwe alinea na een witregel
                uit.append(["alinea", None, ins, s])
                continue
            if na_leeg and vorige[0] == "nr" and s[:1].isupper() and not re.search(r"[.:;,]$", vorige[3]):
                # titel van een punt, gevolgd door tekst
                uit.append(["alinea", None, ins, s])
                continue
            if vorige[0] in ("sub", "rom") and ins <= vorige[2] + 1:
                uit.append(["alinea", None, ins, s])
                continue
            if vorige[3].endswith("\u00ad"):
                vorige[3] = vorige[3][:-1] + s
            elif re.search(r"[a-zë]-$", vorige[3]) and s[:1].islower() and not s.startswith(("en ", "of ")):
                vorige[3] = vorige[3] + s
            else:
                vorige[3] += " " + s
        else:
            uit.append(["alinea", None, ins, s])
    return uit


def bouw(code, pdf):
    L, voetnoten = regels(pdf)
    s = next(i for i, r in enumerate(L) if ART.match(r))
    b = next(i for i, r in enumerate(L) if BIJLAGE.match(r))
    eind_art = next(i for i, r in enumerate(L) if re.match(r"^\s*Deze verordening is verbindend", r))
    noot = re.compile(r"(?<=[\w)]) \((" + "|".join(sorted(voetnoten, key=int)) + r")\)(?=[\s,.;:]|$)") if voetnoten else None
    items = []

    def tekst(t):
        t = re.sub(r"\s+", " ", t).strip()
        return noot.sub("", t) if noot else t

    # artikelen
    i = s
    blokken = []
    while i < eind_art:
        m = ART.match(L[i])
        if m:
            j = i + 1
            while not L[j].strip():
                j += 1
            titel = [L[j].strip()]
            k = j + 1
            while L[k].strip() and not MARKER.match(L[k].strip()) and L[k].strip()[:1].islower():
                titel.append(L[k].strip())
                k += 1
            blokken.append([m.group(1), " ".join(titel), []])
            i = k
            continue
        if blokken:
            blokken[-1][2].append(L[i])
        i += 1
    for nr, titel, rs in blokken:
        art = {"id": f"{code}:{nr}", "vindplaats": f"art. {nr}", "titel": titel}
        items.append(art)
        lid = sub = None
        intro = []
        for soort, n, _, t in eenheden(rs):
            if soort == "nr":
                lid = {"id": f"{art['id']}-lid-{n}", "vindplaats": f"art. {nr} lid {n}", "ouder": art["id"], "tekst": tekst(t)}
                items.append(lid)
                sub = None
            elif soort == "sub":
                ouder = lid or art
                sub = {"id": f"{ouder['id']}-sub-{n}", "vindplaats": f"{ouder['vindplaats']} sub {n}", "ouder": ouder["id"],
                       "tekst": tekst(t)}
                items.append(sub)
            elif soort == "rom":
                items.append({"id": f"{sub['id']}-{n}", "vindplaats": f"{sub['vindplaats']} {n}", "ouder": sub["id"],
                              "tekst": tekst(t)})
            else:
                doel = lid or None
                if doel:
                    doel["tekst"] += " " + tekst(t)
                else:
                    intro.append(tekst(t))
        if intro:
            art["tekst"] = " ".join(intro)

    # bijlage
    hoofd = par = punt = sub = None
    rs = L[b + 1:]
    # eerste regel na BIJLAGE is de titel van de bijlage
    while not rs[0].strip():
        rs.pop(0)
    bijlage_titel = rs.pop(0).strip()
    for soort, n, _, t in eenheden(rs):
        if soort == "nr":
            diepte = n.count(".") + 1
            if diepte == 1:
                hoofd = {"id": f"{code}:Bijlage-{n}", "vindplaats": f"Bijlage punt {n}", "titel": tekst(t),
                         "hoofdstuk": f"Bijlage: {bijlage_titel}"}
                items.append(hoofd)
                par = punt = sub = None
            elif diepte == 2:
                par = {"id": f"{code}:Bijlage-{n}", "vindplaats": f"Bijlage punt {n}", "ouder": hoofd["id"]}
                if re.search(r"[.:;]$", t.strip()):
                    par["tekst"] = tekst(t)  # genummerde tekst zonder kop (bijvoorbeeld 7.1, 9.1)
                else:
                    par["titel"] = tekst(t)
                items.append(par)
                punt = sub = None
            else:
                ouder = par or hoofd
                punt = {"id": f"{code}:Bijlage-{n}", "vindplaats": f"Bijlage punt {n}", "ouder": ouder["id"], "tekst": tekst(t)}
                items.append(punt)
                sub = None
        elif soort == "sub":
            ouder = punt or par
            sub = {"id": f"{ouder['id']}-sub-{n}", "vindplaats": f"{ouder['vindplaats']} sub {n}", "ouder": ouder["id"],
                   "tekst": tekst(t)}
            items.append(sub)
        elif soort == "rom":
            items.append({"id": f"{sub['id']}-{n}", "vindplaats": f"{sub['vindplaats']} {n}", "ouder": sub["id"],
                          "tekst": tekst(t)})
        else:
            doel = punt or par
            if doel is not None:
                doel["tekst"] = (doel.get("tekst", "") + " " + tekst(t)).strip()
    ids = [x["id"] for x in items]
    dubbel = sorted({x for x in ids if ids.count(x) > 1})
    if dubbel:
        raise SystemExit(f"Dubbele id's: {dubbel}")
    return items, len(blokken)


class Gevouwen(str):
    pass


yaml.add_representer(Gevouwen, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style=">"))


def schrijf(code, items, pad):
    naam, soort, publicatie = KADERS[code]
    for it in items:
        if "tekst" in it and len(it["tekst"]) > 80:
            it["tekst"] = Gevouwen(it["tekst"])
    data = {"kader": {"code": code, "naam": naam, "soort": soort, "publicatie": publicatie, "volledig": True}, "items": items}
    kop = (f"# {naam}, volledig overgenomen uit {publicatie}; gemaakt met scripts/import_eu.py.\n"
           "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md). Overwegingen en voetnoten zijn niet opgenomen.\n")
    pad.write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")


if __name__ == "__main__":
    code, pdf = sys.argv[1], Path(sys.argv[2])
    items, n_art = bouw(code, pdf)
    schrijf(code, items, ROOT / "bronnen" / f"{code}.yaml")
    print(f"{code}: {n_art} artikelen, {len(items)} normregels geschreven naar bronnen/{code}.yaml")
