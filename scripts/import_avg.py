"""Leest de AVG (Verordening (EU) 2016/679) uit het Publicatieblad en verwerkt de rectificaties.

Gebruik:
  python scripts/import_avg.py <avg.pdf> <rectificatie-2018.pdf> <rectificatie-2021.pdf>

Bronnen:
  - Publicatieblad van de Europese Unie L 119 van 4 mei 2016 (CELEX 32016R0679, NL)
  - Rectificatie PB L 127 van 23 mei 2018 (CELEX 32016R0679R(02), NL)
  - Rectificatie PB L 74 van 4 maart 2021 (CELEX 32016R0679R(03), NL)

Alleen het dispositief (artikelen 1 t/m 99) wordt opgenomen, niet de overwegingen.
Rectificaties op artikelen worden in volgorde toegepast. Elke "in plaats van"-tekst moet precies
een keer in het genoemde artikel voorkomen; anders stopt het script. Per normregel staat in
`rectificatie` welke rectificatie de tekst heeft gewijzigd.
Id's: AVG:28, AVG:28-lid-3, AVG:28-lid-3-sub-h, AVG:4-punt-8.
"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
NAAM = "Algemene verordening gegevensbescherming"
PUBLICATIE = ("Publicatieblad van de Europese Unie L 119 van 4 mei 2016 (Verordening (EU) 2016/679), "
              "met rectificaties PB L 127 van 23 mei 2018 en PB L 74 van 4 maart 2021")
RECTIFICATIES = ["PB L 127 van 23 mei 2018", "PB L 74 van 4 maart 2021"]

HFD = re.compile(r"^\s*HOOFDSTUK ([IVXL]+)\s*$")
AFD = re.compile(r"^\s*Afdeling (\d+)\s*$")
ART = re.compile(r"^\s*Artikel (\d+)\s*$")
EENHEID = re.compile(r"^\s*(\d{1,2}\.|\d{1,2}\)|[a-z]\))\s+\S")
VOETNOOT = re.compile(r"(Raad) \((19|20)\)")
KOP = re.compile(r"^\s*(L \d+/\d+\s+NL\s+Publicatieblad|\d+\.\d+\.\d{4}\s+NL\s+Publicatieblad).*$")


def txt(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def eenheden(regels):
    """Voegt afgebroken regels samen; elke lid-, punt- of onderdeelregel begint een nieuwe eenheid."""
    uit = []
    for r in regels:
        if not r.strip():
            continue
        s = re.sub(r"\s+", " ", r.strip())
        if EENHEID.match(r) or not uit:
            uit.append(s)
        elif re.match(r"^[a-z]\)", uit[-1]) and not r[:1].isspace() and not uit[-1].endswith(("\u00ad", "-")):
            # regel zonder inspringing na een onderdeel: nieuwe alinea van het lid
            uit.append("¶ " + s)
        elif uit[-1].endswith("\u00ad"):
            uit[-1] = uit[-1][:-1] + s
        elif uit[-1].endswith("-"):
            uit[-1] += s
        else:
            uit[-1] += " " + s
    return uit


def artikelen(tekst):
    L = tekst.splitlines()
    s = next(i for i, r in enumerate(L) if HFD.match(r))
    e = next(i for i, r in enumerate(L) if "Gedaan te Brussel" in r)
    arts, hfd, afd, i = {}, None, None, s
    huidig = None
    while i < e:
        r = L[i]
        if HFD.match(r):
            j = i + 1
            while not L[j].strip():
                j += 1
            hfd, afd = f"{HFD.match(r).group(1)}. {L[j].strip()}", None
            i = j + 1
            continue
        if AFD.match(r):
            j = i + 1
            while not L[j].strip():
                j += 1
            afd = f"Afdeling {AFD.match(r).group(1)}. {L[j].strip()}"
            i = j + 1
            continue
        m = ART.match(r)
        if m:
            j = i + 1
            while not L[j].strip():
                j += 1
            huidig = {"nr": m.group(1), "titel": L[j].strip(), "hoofdstuk": hfd if not afd else f"{hfd} ({afd})",
                      "regels": []}
            arts[huidig["nr"]] = huidig
            i = j + 1
            continue
        if huidig is not None:
            huidig["regels"].append(r)
        i += 1
    for a in arts.values():
        a["tekst"] = "\n".join(eenheden(a["regels"]))
        a["tekst"] = VOETNOOT.sub(r"\1", a["tekst"])
        a["gewijzigd"] = set()
    return arts


def rectificaties(tekst):
    """Geeft (artikel, plaats, oud, nieuw) voor elke rectificatie op een artikel."""
    L = [r for r in tekst.splitlines() if not KOP.match(r)]
    blokken, huidig = [], None
    for r in L:
        m = re.match(r"^\s*(?:\d+\.\s+)?Bladzijde \d+, (.*):\s*$", r)
        if m:
            huidig = {"plaats": m.group(1), "regels": []}
            blokken.append(huidig)
        elif huidig is not None:
            huidig["regels"].append(r)
    uit = []
    for b in blokken:
        am = re.match(r"artikel (\d+)", b["plaats"])
        if not am:
            continue
        t = "\n".join(b["regels"])
        oud, nieuw = re.split(r"^\s*lezen:", t, maxsplit=1, flags=re.M)
        oud = re.sub(r"^\s*in plaats van:", "", oud, flags=re.M)
        uit.append((am.group(1), b["plaats"], schoon(oud), schoon(nieuw)))
    return uit


def schoon(t):
    t = t.split("_____")[0]
    regels = [r for r in t.splitlines()]
    t = "\n".join(eenheden(regels)).strip()
    t = re.sub(r"^„", "", t)
    t = re.sub(r"”\s*[,.]?\s*$", "", t)
    return t


def compact(t):
    """Tekst zonder witruimte, met per teken de positie in het origineel."""
    tekens, pos = [], []
    for i, c in enumerate(t):
        if not c.isspace() and c not in "\u00ad¶":
            tekens.append("'" if c in "’‘" else c)
            pos.append(i)
    return "".join(tekens), pos


def norm_woord(w):
    return w.replace("’", "'").replace("\u00ad", "")


def zoek(t, deel, start):
    """Zoekt deel in t vanaf start. Eerst exact (zonder witruimte), anders op woordniveau met een
    gelijkenis van minstens 0,85. Geeft (begin, eind, exact) of None."""
    c, pos = compact(t)
    co, _ = compact(deel)
    hits = [k for k in range(len(c)) if c.startswith(co, k) and pos[k] >= start]
    if len(hits) == 1:
        k = hits[0]
        return pos[k], pos[k + len(co) - 1] + 1, True
    if len(hits) > 1:
        return None
    W = [(m.start(), m.end(), norm_woord(m.group())) for m in re.finditer(r"[^\s¶]+", t) if m.start() >= start]
    O = [norm_woord(w) for w in deel.split()]
    beste, plek = 0, None
    for i in range(len(W)):
        for d in range(-3, 4):
            n = len(O) + d
            if n <= 0 or i + n > len(W):
                continue
            r = difflib.SequenceMatcher(None, [w[2] for w in W[i:i + n]], O, autojunk=False).ratio()
            if r > beste:
                beste, plek = r, (W[i][0], W[i + n - 1][1])
    if beste >= 0.85:
        return plek[0], plek[1], False
    return None


def pas_toe(art, oud, nieuw):
    """Past een rectificatie toe. Geeft None (exact), "afwijkend" (oud anders geciteerd dan de bron) of een fout."""
    split = r"\[…\]|…"
    delen_oud = [d.strip() for d in re.split(split, oud)]
    delen_nieuw = [d.strip() for d in re.split(split, nieuw)]
    if len(delen_oud) != len(delen_nieuw):
        return "weglating niet gelijk in oud en nieuw"
    t = art["tekst"]
    start, vervang, exact = 0, [], True
    for d_oud, d_nieuw in zip(delen_oud, delen_nieuw):
        if compact(d_oud)[0] == compact(d_nieuw)[0] and len(compact(d_oud)[0]) < 4:
            continue  # alleen een lidnummer of leesteken naast een weglating: verandert niet
        if not d_oud:
            return "leeg deel"
        r = zoek(t, d_oud, start)
        if r is None:
            return "niet gevonden"
        a, b, ex = r
        exact = exact and ex
        vervang.append((a, b, d_nieuw))
        start = b
    for a, b, d in reversed(vervang):
        t = t[:a] + d + t[b:]
    art["tekst"] = t
    return None if exact else "afwijkend"


def items(arts):
    uit = []
    for nr, a in arts.items():
        art_id = f"AVG:{nr}"
        art = {"id": art_id, "vindplaats": f"art. {nr}", "titel": a["titel"], "hoofdstuk": a["hoofdstuk"]}
        uit.append(art)
        intro, lid, punt = [], None, None
        for e in a["tekst"].split("\n"):
            m = re.match(r"^(\d{1,2})\.\s+(.*)$", e)
            if m:
                lid = {"id": f"{art_id}-lid-{m.group(1)}", "vindplaats": f"art. {nr} lid {m.group(1)}",
                       "ouder": art_id, "tekst": m.group(2)}
                punt = None
                uit.append(lid)
                continue
            m = re.match(r"^(\d{1,2})\)\s+(.*)$", e)
            if m:
                punt = {"id": f"{art_id}-punt-{m.group(1)}", "vindplaats": f"art. {nr} punt {m.group(1)}",
                        "ouder": art_id, "tekst": m.group(2)}
                uit.append(punt)
                continue
            m = re.match(r"^([a-z])\)\s+(.*)$", e)
            if m:
                ouder = punt or lid or art
                uit.append({"id": f"{ouder['id']}-sub-{m.group(1)}",
                            "vindplaats": f"{ouder['vindplaats']} sub {m.group(1)}",
                            "ouder": ouder["id"], "tekst": m.group(2)})
                continue
            if e.startswith("¶ "):
                e = e[2:]
                (lid or art).setdefault("tekst", "")
                if lid:
                    lid["tekst"] += " " + e
                    continue
            doel = punt or lid or None
            if doel is None and not uit[-1].get("ouder"):
                intro.append(e)
            elif doel is None:
                intro.append(e)
            else:
                # alinea na de onderdelen hoort bij het lid
                doel["tekst"] += " " + e
        if intro:
            art["tekst"] = " ".join(intro)
        if a["gewijzigd"]:
            for it in uit:
                if it["id"] == art_id or it.get("ouder", "").startswith(art_id):
                    pass
            art["rectificatie"] = sorted(a["gewijzigd"])
    ids = [x["id"] for x in uit]
    dubbel = sorted({x for x in ids if ids.count(x) > 1})
    if dubbel:
        raise SystemExit(f"Dubbele id's: {dubbel}")
    return uit


class Gevouwen(str):
    pass


yaml.add_representer(Gevouwen, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style=">"))


def main(avg, *rect):
    arts = artikelen(txt(avg))
    fouten, afwijkend = [], []
    n = 0
    for bron, pdf in zip(RECTIFICATIES, rect):
        for nr, plaats, oud, nieuw in rectificaties(txt(pdf)):
            if plaats.endswith("titel"):
                if compact(arts[nr]["titel"])[0] != compact(oud)[0]:
                    afwijkend.append(f"{bron}, {plaats}: bron '{arts[nr]['titel']}', geciteerd '{oud}'")
                arts[nr]["titel"] = nieuw
                fout = None
            else:
                fout = pas_toe(arts[nr], oud, nieuw)
            if fout and fout != "afwijkend":
                fouten.append(f"{bron}, {plaats}: {fout}")
                continue
            if fout == "afwijkend":
                afwijkend.append(f"{bron}, {plaats}")
            arts[nr]["gewijzigd"].add(f"{bron} ({plaats})")
            n += 1
    if fouten:
        raise SystemExit("Rectificaties niet toegepast:\n  " + "\n  ".join(fouten))
    lijst = items(arts)
    for it in lijst:
        if "tekst" in it and len(it["tekst"]) > 80:
            it["tekst"] = Gevouwen(it["tekst"])
    data = {"kader": {"code": "AVG", "naam": NAAM, "soort": "verordening", "publicatie": PUBLICATIE,
                      "volledig": True}, "items": lijst}
    kop = (f"# {NAAM}, artikelen 1 t/m 99 volledig overgenomen uit {PUBLICATIE}; gemaakt met scripts/import_avg.py.\n"
           "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md). Overwegingen zijn niet opgenomen.\n")
    (ROOT / "bronnen" / "AVG.yaml").write_text(kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100),
                                               encoding="utf-8")
    if afwijkend:
        print("Rectificatie toegepast, maar de oude tekst is in de rectificatie anders geciteerd dan in de bron:")
        for a in afwijkend:
            print("  " + a)
    print(f"AVG: {len(arts)} artikelen, {len(lijst)} normregels, {n} rectificaties toegepast")


if __name__ == "__main__":
    main(*sys.argv[1:])
