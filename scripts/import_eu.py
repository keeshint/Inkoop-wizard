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
    "CRA": ("Cyber Resilience Act (Verordening (EU) 2024/2847)", "verordening",
            "Publicatieblad van de Europese Unie, L-serie, 2024/2847 van 20 november 2024 (Verordening cyberweerbaarheid), "
            "met rectificaties PB L 2025/90555 (2 juli 2025) en PB L 2025/90828 (17 oktober 2025)"),
    "UV2024-2690": ("NIS2-uitvoeringsverordening (EU) 2024/2690", "verordening",
                    "Publicatieblad van de Europese Unie, L-serie, 2024/2690 van 18 oktober 2024 "
                    "(Uitvoeringsverordening (EU) 2024/2690 van de Commissie van 17 oktober 2024)"),
}
RECTIFICATIES = {
    "CRA": [
        ("CRA:64-lid-10", "In afwijking van de leden 3 tot en met 9", "In afwijking van de leden 2 tot en met 9",
         "PB L 2025/90555 van 2 juli 2025 (artikel 64, lid 10, inleidend gedeelte)"),
        ("CRA:67", "69) Verordening (EU) 2024/2847", "72) Verordening (EU) 2024/2847",
         "PB L 2025/90828 van 17 oktober 2025 (artikel 67)"),
    ],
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


MARKER = re.compile(r"^(\d+(?:\.\d+)*)\.\s+(\S.*)$|^([a-z]{1,4})\)\s+(\S.*)$|^(\d+)\)\s+(\S.*)$")
DEEL = re.compile(r"^(Deel|Klasse) ([IVX]+)\b\s*(.*)$")
HFD = re.compile(r"^\s*HOOFDSTUK ([IVX]+)\s*$")
AFD = re.compile(r"^\s*AFDELING ([IVX\d]+)\s*$", re.I)


def eenheden(L):
    """Groepeert regels tot eenheden: [soort, nummer, inspringing, tekst, na_witregel].
    soort: 'nr' (1. of 1.1.1.), 'punt' (1)), 'sub' (a)), 'rom' (ii)), 'deel' (Deel I, Klasse I), 'alinea'."""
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
        d = DEEL.match(s)
        if d:
            uit.append(["deel", d.group(2), ins, d.group(3), na_leeg, d.group(1)])
            laatste_letter_insp = None
            continue
        m = MARKER.match(s)
        if m and m.group(1):
            uit.append(["nr", m.group(1), ins, m.group(2), na_leeg])
            laatste_letter_insp = None
            continue
        if m and m.group(5):
            uit.append(["punt", m.group(5), ins, m.group(6), na_leeg])
            laatste_letter_insp = None
            continue
        if m and m.group(3):
            tok = m.group(3)
            if tok in ROMEINS and laatste_letter_insp is not None and ins > laatste_letter_insp + 2:
                uit.append(["rom", tok, ins, m.group(4), na_leeg])
                continue
            if len(tok) == 1:
                uit.append(["sub", tok, ins, m.group(4), na_leeg])
                laatste_letter_insp = ins
                continue
        if uit:
            vorige = uit[-1]
            if na_leeg and re.search(r"[.:;)]$", vorige[3]) and s[:1].isupper():
                uit.append(["alinea", None, ins, s, True])
                continue
            if na_leeg and vorige[0] in ("nr", "deel") and s[:1].isupper() and not re.search(r"[.:;,]$", vorige[3]):
                uit.append(["alinea", None, ins, s, True])
                continue
            if vorige[0] == "deel" and s[:1].isupper():
                uit.append(["alinea", None, ins, s, na_leeg])
                continue
            if vorige[0] in ("sub", "rom", "punt") and ins <= vorige[2] + 1 and not vorige[0] == "punt":
                uit.append(["alinea", None, ins, s, na_leeg])
                continue
            if vorige[3].endswith("\u00ad"):
                vorige[3] = vorige[3][:-1] + s
            elif re.search(r"[a-zë]-$", vorige[3]) and s[:1].islower() and not s.startswith(("en ", "of ")):
                vorige[3] = vorige[3] + s
            else:
                vorige[3] += " " + s
        else:
            uit.append(["alinea", None, ins, s, na_leeg])
    return uit


def bouw(code, pdf):
    L, voetnoten = regels(pdf)
    s = next(i for i, r in enumerate(L) if ART.match(r) or HFD.match(r))
    bijlagen = [i for i, r in enumerate(L) if BIJLAGE.match(r)]
    eind_art = next(i for i, r in enumerate(L) if re.match(r"^\s*Deze verordening is verbindend", r))
    noot = re.compile(r"(?<=[\w)]) \((" + "|".join(sorted(voetnoten, key=int)) + r")\)(?=[\s,.;:]|$)") if voetnoten else None
    items = []

    def tekst(t):
        t = re.sub(r"\s+", " ", t).strip()
        return noot.sub("", t) if noot else t

    def volgende(i):
        j = i + 1
        while not L[j].strip():
            j += 1
        return j

    # artikelen, met hoofdstuk en afdeling
    i, hfd, afd = s, None, None
    blokken = []
    while i < eind_art:
        if HFD.match(L[i]):
            j = volgende(i)
            hfd, afd = f"{HFD.match(L[i]).group(1)}. {L[j].strip()}", None
            i = j + 1
            while L[i].strip() and L[i].strip()[:1].islower():
                hfd += " " + L[i].strip()
                i += 1
            continue
        if AFD.match(L[i]):
            j = volgende(i)
            afd = f"Afdeling {AFD.match(L[i]).group(1)}. {L[j].strip()}"
            i = j + 1
            continue
        m = ART.match(L[i])
        if m:
            j = volgende(i)
            titel = [L[j].strip()]
            k = j + 1
            while L[k].strip() and not MARKER.match(L[k].strip()) and L[k].strip()[:1].islower():
                titel.append(L[k].strip())
                k += 1
            blokken.append([m.group(1), " ".join(titel), [], hfd if not afd else f"{hfd} ({afd})"])
            i = k
            continue
        if blokken:
            blokken[-1][2].append(L[i])
        i += 1
    for nr, titel, rs, hoofdstuk in blokken:
        art = {"id": f"{code}:{nr}", "vindplaats": f"art. {nr}", "titel": titel}
        if hoofdstuk:
            art["hoofdstuk"] = hoofdstuk
        items.append(art)
        lid = punt = sub = None
        intro = []
        for soort, n, _, t, *_ in eenheden(rs):
            if soort == "nr":
                lid = {"id": f"{art['id']}-lid-{n}", "vindplaats": f"art. {nr} lid {n}", "ouder": art["id"], "tekst": tekst(t)}
                items.append(lid)
                punt = sub = None
            elif soort == "punt":
                ouder = lid or art
                punt = {"id": f"{ouder['id']}-punt-{n}", "vindplaats": f"{ouder['vindplaats']} punt {n}",
                        "ouder": ouder["id"], "tekst": tekst(t)}
                if any(x["id"] == punt["id"] for x in items):  # punt in een wijzigingsartikel: tekst
                    (lid or art).setdefault("tekst", "")
                    (lid or art)["tekst"] += f" {n}) " + tekst(t)
                    punt = None
                    continue
                items.append(punt)
                sub = None
            elif soort == "sub":
                ouder = punt or lid or art
                sub = {"id": f"{ouder['id']}-sub-{n}", "vindplaats": f"{ouder['vindplaats']} sub {n}", "ouder": ouder["id"],
                       "tekst": tekst(t)}
                if any(x["id"] == sub["id"] for x in items):
                    ouder["tekst"] = ouder.get("tekst", "") + f" {n}) " + tekst(t)
                    continue
                items.append(sub)
            elif soort == "rom":
                items.append({"id": f"{sub['id']}-{n}", "vindplaats": f"{sub['vindplaats']} {n}", "ouder": sub["id"],
                              "tekst": tekst(t)})
            elif soort == "deel":
                (lid or art).setdefault("tekst", "")
                (lid or art)["tekst"] += " " + tekst(f"{n} {t}")
            else:
                doel = lid or None
                if doel:
                    doel["tekst"] += " " + tekst(t)
                else:
                    intro.append(tekst(t))
        if intro:
            art["tekst"] = (" ".join(intro) + " " + art.get("tekst", "")).strip()

    # bijlagen
    grenzen = bijlagen + [len(L)]
    for bi, start in enumerate(bijlagen):
        rom = (BIJLAGE.match(L[start]).group(1) or "").strip()
        prefix = f"{code}:Bijlage" + (f"-{rom}" if rom else "")
        plaats = "Bijlage" + (f" {rom}" if rom else "")
        rs = L[start + 1:grenzen[bi + 1]]
        while not rs[0].strip():
            rs.pop(0)
        titel = [rs.pop(0).strip()]
        while rs and rs[0].strip() and rs[0].strip().isupper():
            titel.append(rs.pop(0).strip())
        bijlage_titel = " ".join(titel)
        kop = {"id": prefix, "vindplaats": plaats, "titel": bijlage_titel}
        if rom:
            items.append(kop)
        E = eenheden(rs)
        nummers = [e[1] for e in E if e[0] == "nr"]
        deel = None
        laatste = {}  # diepte -> item
        punt = sub = None
        for idx, (soort, n, _, t, na_leeg, *rest) in enumerate(E):
            basis = deel or (kop if rom else None)
            if soort == "deel":
                deel = {"id": f"{prefix}-{rest[0].lower()}-{n}", "vindplaats": f"{plaats} {rest[0].lower()} {n}",
                        "titel": tekst(f"{rest[0]} {n} {t}".strip())}
                if rom:
                    deel["ouder"] = kop["id"]
                items.append(deel)
                laatste, punt, sub = {}, None, None
                continue
            if soort in ("nr", "punt"):
                diepte = n.count(".") + 1 if soort == "nr" else 1
                ouder = laatste.get(diepte - 1) or basis
                vid = f"{deel['id'] if deel else prefix}-{n}"
                item = {"id": vid, "vindplaats": f"{deel['vindplaats'] if deel else plaats} punt {n}"}
                if ouder:
                    item["ouder"] = ouder["id"]
                elif not rom:
                    item["hoofdstuk"] = f"Bijlage: {bijlage_titel}"
                heeft_kinderen = any(x.startswith(n + ".") for x in nummers)
                gevolgd_door_tekst = idx + 1 < len(E) and E[idx + 1][0] == "alinea" and E[idx + 1][4]
                if soort == "nr" and not re.search(r"[.:;,]$", t.strip()) and (heeft_kinderen or gevolgd_door_tekst):
                    item["titel"] = tekst(t)
                else:
                    item["tekst"] = tekst(t)
                items.append(item)
                laatste = {k: v for k, v in laatste.items() if k < diepte}
                laatste[diepte] = item
                punt, sub = item, None
            elif soort == "sub":
                ouder = punt or basis
                sub = {"id": f"{ouder['id']}-sub-{n}", "vindplaats": f"{ouder['vindplaats']} sub {n}", "ouder": ouder["id"],
                       "tekst": tekst(t)}
                items.append(sub)
            elif soort == "rom":
                items.append({"id": f"{sub['id']}-{n}", "vindplaats": f"{sub['vindplaats']} {n}", "ouder": sub["id"],
                              "tekst": tekst(t)})
            else:
                doel = punt or basis
                if doel is not None:
                    doel["tekst"] = (doel.get("tekst", "") + " " + tekst(t)).strip()
    ids = [x["id"] for x in items]
    dubbel = sorted({x for x in ids if ids.count(x) > 1})
    if dubbel:
        raise SystemExit(f"Dubbele id's: {dubbel}")
    for ref, oud, nieuw, bron in RECTIFICATIES.get(code, []):
        it = next(x for x in items if x["id"] == ref)
        if it.get("tekst", "").count(oud) != 1:
            raise SystemExit(f"Rectificatie {bron} niet toepasbaar op {ref}")
        it["tekst"] = it["tekst"].replace(oud, nieuw)
        it.setdefault("rectificatie", []).append(bron)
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
