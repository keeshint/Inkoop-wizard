"""Controleert de hele datastructuur en bouwt de data voor de tool.

Gebruik:  python scripts/build.py
Uitvoer:  docs/data/model.json en docs/data/data.js
Controleert per bestand het schema en daarna de verwijzingen tussen de tabellen:
  eis -> categorie, eis -> activatieregel, eis -> bronnen, ABRO-reikwijdte -> vragen en bronnen,
  duiding -> normregels en dreigingen (gevolg bij ontbreken, geen generiek risico),
  dreiging -> beheersmaatregelen (ISO 27002 of Borgingsproduct AVG) met status van de koppeling,
  regel/tonen_als -> vraag en geldige antwoordwaarden, bron -> gekoppelde bronnen.
Stopt met foutcode 1 bij een fout. Waarschuwingen (bijv. ongebruikte bronnen) stoppen de build niet.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data"
fouten, waarschuwingen = [], []


def schema(naam):
    return Draft202012Validator(json.loads((ROOT / "schema" / naam).read_text(encoding="utf-8")))


def laad(pad, validator):
    rel = pad.relative_to(ROOT)
    try:
        data = yaml.safe_load(pad.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        fouten.append(f"{rel}: geen geldige YAML ({e})")
        return None
    for f in validator.iter_errors(data):
        plek = "/".join(str(p) for p in f.path) or "(bestand)"
        fouten.append(f"{rel}: {plek}: {f.message}")
    return data


def versiegegevens(model):
    """Versienummer plus een code die verandert zodra de inhoud of de pagina verandert.

    Is de code gelijk aan die in docs/versie.json, dan blijft het bouwmoment staan. Zo houdt dezelfde inhoud dezelfde datum.
    """
    v = yaml.safe_load((ROOT / "model" / "versie.yaml").read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+\.\d+", str(v.get("versie", ""))):
        sys.exit("model/versie.yaml: versie moet de vorm 1.2 hebben, tussen aanhalingstekens")
    for veld in ("adres", "verhuisd_naar"):
        if v.get(veld) and not re.fullmatch(r"https://\S+/", v[veld]):
            sys.exit(f"model/versie.yaml: {veld} moet met https:// beginnen en met / eindigen")
    h = hashlib.sha256(json.dumps(model, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    for f in ("index.html", "xlsx.js"):
        h.update((ROOT / "docs" / f).read_text(encoding="utf-8").encode("utf-8"))
    code = h.hexdigest()[:8]
    nu = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pad = ROOT / "docs" / "versie.json"
    try:
        oud = json.loads(pad.read_text(encoding="utf-8"))
        if oud["code"] == code and oud["versie"] == v["versie"]:
            nu = oud["gebouwd_op"]
    except (OSError, ValueError, KeyError):
        pass
    uit = {"versie": v["versie"], "code": code, "gebouwd_op": nu, "adres": v["adres"], "verhuisd_naar": v.get("verhuisd_naar") or ""}
    pad.write_text(json.dumps(uit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return uit


def los_bestand():
    """Zet pagina, gegevens en Excel-export in een enkel html-bestand dat zonder map en zonder internet werkt."""
    docs = ROOT / "docs"
    s = (docs / "index.html").read_text(encoding="utf-8")
    for naam in ("data/data.js", "xlsx.js"):
        tag = f'<script src="{naam}"></script>'
        if s.count(tag) != 1:
            sys.exit(f"docs/index.html: {tag} niet precies één keer gevonden")
        js = re.sub(r"<(/script|!--)", r"<\\\1", (docs / naam).read_text(encoding="utf-8"), flags=re.I)   # anders sluit de tekst het scriptblok
        s = s.replace(tag, "<script>\n" + js + "</script>")
    (docs / "inkoopselectietool.html").write_text(s, encoding="utf-8")


def main():
    # --- categorieën
    cats = yaml.safe_load((ROOT / "model/categorieen.yaml").read_text(encoding="utf-8"))["categorieen"]
    cat_ids = {c["id"] for c in cats}

    # --- regels
    regels = laad(ROOT / "regels/activatie.yaml", schema("regels.schema.json")) or {"afgeleid": {}, "regels": []}
    regel_ids = [r["id"] for r in regels["regels"]]
    for r in set(regel_ids):
        if regel_ids.count(r) > 1:
            fouten.append(f"regels/activatie.yaml: regel {r} komt dubbel voor")

    # --- vragen per stap
    stappen, sleutels = [], {}
    for pad in sorted((ROOT / "vragen").glob("*.yaml")):
        st = laad(pad, schema("vragen.schema.json"))
        if not st:
            continue
        st["_bestand"] = pad.name
        if st.get("tbbtabel"):
            # categorie en celteksten letterlijk uit bijlage 1 Cbr; een lege cel is geen keuze, behalve onder de drempel ("geen")
            tab = yaml.safe_load((ROOT / st["tbbtabel"]).read_text(encoding="utf-8"))
            if sorted(q.get("bijlage1", 0) for q in st["vragen"]) != list(range(1, len(tab["categorieen"]) + 1)):
                fouten.append(f"vragen/{pad.name}: niet elke rij van {st['tbbtabel']} heeft precies één vraag")
            else:
                for q in st["vragen"]:
                    cat = tab["categorieen"][q.pop("bijlage1") - 1]
                    q.update({"vraag": cat["categorie"].rstrip("."), "tabel": True, "opties": [
                        {"waarde": k, "label": "Geen" if k == "geen" else k.upper(), "toelichting": cat["niveaus"].get(k, "")}
                        for k in ["geen", "tbb4", "tbb3", "tbb2", "tbb1"] if k == "geen" or k in cat["niveaus"]]})
            st["tabelbron"] = tab["bron"]
            del st["tbbtabel"]
        if st.get("baselinetoets"):
            # één vraag per aspect van de baselinetoets; bij elk niveau de omschrijving uit bijlage 2 Cbr als grondslag
            bt = yaml.safe_load((ROOT / st["baselinetoets"]).read_text(encoding="utf-8"))
            tab = yaml.safe_load((ROOT / st["impacttabel"]).read_text(encoding="utf-8"))
            labels = {"zeer_laag": "Zeer laag", "laag": "Laag", "middel": "Middel", "hoog": "Hoog", "zeer_hoog": "Zeer hoog"}
            impact = []
            afw = st.pop("afwijkingen", {})
            for nr in afw:
                if nr not in [str(a["nr"]) for a in bt["aspecten"]]:
                    fouten.append(f"vragen/{pad.name}: afwijking voor onbekend aspect {nr}")
            for a in bt["aspecten"]:
                x = afw.get(str(a["nr"]), {})
                a = {**a, **{k: v for k, v in x.items() if k != "reden"}}
                cat = tab["categorieen"][a["bijlage2"] - 1]
                impact.append({
                    "sleutel": f"imp_{a['nr']:02d}", "code": f"B{a['nr']}",
                    "vraag": a["aspect"].replace(" — ", ": ") + ("" if a["telt_mee"] else " (informatief, telt niet mee)"),
                    "toelichting": a["vraag"], **({"afwijking": x["reden"]} if x.get("reden") else {}), "tabel": True, "impact": True, "telt_mee": a["telt_mee"], "biv": a["biv"],
                    "bijlage2": cat["categorie"],
                    "tonen_als": {"vraag": "belang_bron", "in": ["baselinetoets"]},
                    "opties": [{"waarde": k, "label": v, "toelichting": a["niveaus"][k],
                                "grondslag": cat["niveaus"].get(k, "")} for k, v in labels.items()]})
            pos = next(i for i, q in enumerate(st["vragen"]) if q["sleutel"] == "locatie_risico")
            st["vragen"] = st["vragen"][:pos] + impact + st["vragen"][pos:]
            st["impactbron"] = tab["bron"]
            del st["baselinetoets"], st["impacttabel"]
        stappen.append(st)
        for q in st["vragen"]:
            if q["sleutel"] in sleutels:
                fouten.append(f"vragen/{pad.name}: sleutel {q['sleutel']} bestaat al")
            sleutels[q["sleutel"]] = None if q.get("invoer") else [o["waarde"] for o in q["opties"]]
        for a in st.get("assen", []):
            for s in a["vragen"]:
                if s not in [q["sleutel"] for q in st["vragen"]]:
                    fouten.append(f"vragen/{pad.name}: as '{a['titel']}' verwijst naar onbekende vraag {s}")
    for naam, af in regels["afgeleid"].items():
        sleutels[naam] = af["waarden"]
    stappen.sort(key=lambda s: s["stap"])

    def check_voorwaarde(vw, waar):
        if not isinstance(vw, dict) or len(vw) == 0:
            fouten.append(f"{waar}: lege of ongeldige voorwaarde")
            return
        if "altijd" in vw:
            return
        if "alle" in vw or "een_van" in vw:
            for sub in vw.get("alle", []) + vw.get("een_van", []):
                check_voorwaarde(sub, waar)
            return
        if "vraag" in vw and "in" in vw:
            if vw["vraag"] not in sleutels:
                fouten.append(f"{waar}: onbekende vraag '{vw['vraag']}'")
                return
            if sleutels[vw["vraag"]] is None:
                fouten.append(f"{waar}: '{vw['vraag']}' is een invoervraag en kan geen voorwaarde zijn")
                return
            for w in vw["in"]:
                if w not in sleutels[vw["vraag"]]:
                    fouten.append(f"{waar}: '{w}' is geen geldig antwoord op '{vw['vraag']}'")
            return
        fouten.append(f"{waar}: voorwaarde niet herkend: {vw}")

    for r in regels["regels"]:
        check_voorwaarde(r["voorwaarde"], f"regels/activatie.yaml: regel {r['id']}")
    for st in stappen:
        if "tonen_als" in st:
            check_voorwaarde(st["tonen_als"], f"vragen/{st['_bestand']}")
        for q in st["vragen"]:
            if "tonen_als" in q:
                check_voorwaarde(q["tonen_als"], f"vragen/{st['_bestand']}: {q['sleutel']}")
            for v in q.get("vooraf", []):
                check_voorwaarde(v["als"], f"vragen/{st['_bestand']}: {q['sleutel']} (vooraf)")
                if v["waarde"] not in (sleutels[q["sleutel"]] or []):
                    fouten.append(f"vragen/{st['_bestand']}: {q['sleutel']}: '{v['waarde']}' (vooraf) is geen geldig antwoord")

    # --- bronnen
    bronnen, kaders = {}, {}
    for pad in sorted((ROOT / "bronnen").glob("*.yaml")):
        b = laad(pad, schema("bronnen.schema.json"))
        if not b:
            continue
        code = b["kader"]["code"]
        if code != pad.stem:
            fouten.append(f"bronnen/{pad.name}: kadercode {code} komt niet overeen met bestandsnaam")
        kaders[code] = b["kader"]
        for it in b["items"]:
            if not it["id"].startswith(code + ":"):
                fouten.append(f"bronnen/{pad.name}: {it['id']} hoort niet bij kader {code}")
            if it["id"] in bronnen:
                fouten.append(f"bronnen/{pad.name}: {it['id']} komt dubbel voor")
            bronnen[it["id"]] = {**it, "kader": code}
    for bid, b in bronnen.items():
        if b.get("ouder") and b["ouder"] not in bronnen:
            fouten.append(f"bronnen/{b['kader']}.yaml: {bid} verwijst naar onbekend bovenliggend item {b['ouder']}")
        for k in b.get("koppelingen", []):
            if k not in bronnen:
                fouten.append(f"bronnen/{b['kader']}.yaml: {bid} koppelt naar onbekende bron {k}")

    # --- eisen
    eisen, ids = [], set()
    ev = schema("eis.schema.json")
    for pad in sorted((ROOT / "eisen").rglob("*.yaml")):
        rel = pad.relative_to(ROOT)
        e = laad(pad, ev)
        if not isinstance(e, dict):
            continue
        eid = e.get("id")
        if eid != pad.stem:
            fouten.append(f"{rel}: id {eid} komt niet overeen met bestandsnaam")
        if eid in ids:
            fouten.append(f"{rel}: id {eid} komt dubbel voor")
        ids.add(eid)
        if e.get("categorie") not in cat_ids:
            fouten.append(f"{rel}: onbekende categorie {e.get('categorie')}")
        elif pad.parent.name != e["categorie"]:
            fouten.append(f"{rel}: staat in map {pad.parent.name} maar heeft categorie {e['categorie']}")
        if e.get("activatie") not in regel_ids:
            fouten.append(f"{rel}: onbekende activatieregel {e.get('activatie')}")
        for a in e.get("aanvullingen", []) + e.get("moscow_als", []):
            if a.get("als") not in regel_ids:
                fouten.append(f"{rel}: aanvullingen of moscow_als met onbekende regel {a.get('als')}")
        # elk invulveld staat in de tekst en elk veld in de tekst is beschreven
        in_tekst = set(re.findall(r"\{veld:([a-z_]+)\}", json.dumps([e.get(k) for k in ("eis", "pve_tekst", "per_niveau", "aanvullingen")])))
        velden = [v["id"] for v in e.get("invulvelden", [])]
        if in_tekst != set(velden) or len(velden) != len(set(velden)):
            fouten.append(f"{rel}: invulvelden {sorted(velden)} passen niet bij de tekst {sorted(in_tekst)}")
        for b in e.get("bronnen", []):
            if b not in bronnen:
                fouten.append(f"{rel}: onbekende bron {b}")
        eisen.append(e)

    # --- reikwijdte ABRO
    rw = yaml.safe_load((ROOT / "model/abro-reikwijdte.yaml").read_text(encoding="utf-8"))
    for soort in rw["soorten"]:
        if soort not in sleutels.get("abro_soort", []):
            fouten.append(f"model/abro-reikwijdte.yaml: '{soort}' is geen antwoord op abro_soort")
    for soort in sleutels.get("abro_soort", []):
        if soort not in rw["soorten"]:
            fouten.append(f"model/abro-reikwijdte.yaml: antwoord '{soort}' op abro_soort ontbreekt")
    for b in rw["gedeeltelijk"]["eisen"] + [p for v in rw["gedeeltelijk"]["voorwaardelijk"] for p in v["paragrafen"]]:
        if b not in bronnen:
            fouten.append(f"model/abro-reikwijdte.yaml: onbekende bron {b}")
    for v in rw["gedeeltelijk"]["voorwaardelijk"]:
        if v["vraag"] not in sleutels:
            fouten.append(f"model/abro-reikwijdte.yaml: onbekende vraag {v['vraag']}")
        elif any(x not in sleutels[v["vraag"]] for x in v["geldt_bij"]):
            fouten.append(f"model/abro-reikwijdte.yaml: ongeldig antwoord in geldt_bij voor {v['vraag']}")

    # --- dreigingen en duiding per normregel
    dr = yaml.safe_load((ROOT / "model/dreigingen.yaml").read_text(encoding="utf-8"))
    codes = {}
    for d in dr["dreigingen"]:
        if d["code"] in codes:
            fouten.append(f"model/dreigingen.yaml: code {d['code']} komt dubbel voor")
        if d["categorie"] not in dr["categorieen"]:
            fouten.append(f"model/dreigingen.yaml: {d['code']} hoort bij een onbekende categorie")
        if not re.fullmatch(r"[A-Z]{2,3}[0-9]{2}[a-z]?", d["code"]):
            fouten.append(f"model/dreigingen.yaml: code {d['code']} heeft een ongeldige vorm")
        for b in d.get("beheerst_door", []):
            if b not in bronnen:
                fouten.append(f"model/dreigingen.yaml: {d['code']} verwijst naar onbekende beheersmaatregel {b}")
            elif bronnen[b]["kader"] not in ("ISO27002", "IBD-BP-AVG"):
                fouten.append(f"model/dreigingen.yaml: {d['code']}: {b} is geen ISO 27002-beheersmaatregel of Borgingsproduct-paragraaf")
        if d.get("beheerst_door") and (d.get("koppeling") or {}).get("status") not in ("beoordeeld", "concept"):
            fouten.append(f"model/dreigingen.yaml: {d['code']} heeft beheerst_door zonder koppeling.status beoordeeld of concept")
        codes[d["code"]] = d
    duiding = {}
    dv = schema("duiding.schema.json")
    for pad in sorted((ROOT / "duiding").glob("*.yaml")):
        du = laad(pad, dv)
        if not du:
            continue
        rel = f"duiding/{pad.name}"
        if du["kader"] != pad.stem or du["kader"] not in kaders:
            fouten.append(f"{rel}: kader {du['kader']} past niet bij de bestandsnaam of bestaat niet in bronnen/")
        for it in du["items"]:
            b = it["bron"]
            if b not in bronnen:
                fouten.append(f"{rel}: onbekende normregel {b}")
            elif bronnen[b]["kader"] != du["kader"]:
                fouten.append(f"{rel}: {b} hoort niet bij kader {du['kader']}")
            if b in duiding:
                fouten.append(f"{rel}: {b} heeft al een duiding")
            for c in it.get("dreigingen", []):
                if c not in codes:
                    fouten.append(f"{rel}: {b} verwijst naar onbekende dreiging {c}")
            if "pve" in it and du["doelgroep"] == "opdrachtgever":
                fouten.append(f"{rel}: {b} heeft een PvE-tekst, maar dit kader geldt voor de opdrachtgever")
            if it["status"] == "beoordeeld" and not (it.get("biv") and it.get("dreigingen") and it.get("gevolg")):
                fouten.append(f"{rel}: {b} staat op beoordeeld maar mist BIV, dreigingen of gevolg bij ontbreken")
            duiding[b] = {k: v for k, v in it.items() if k != "bron"}

    # --- doel per beheersmaatregel (ISO 27002), in eigen woorden
    bm = yaml.safe_load((ROOT / "model/beheersmaatregelen.yaml").read_text(encoding="utf-8"))
    nrs = [x["nr"] for x in bm["beheersmaatregelen"]]
    for code in ("ISO27002", "BIO2"):
        verwacht = {b["id"].split(":")[1] for b in bronnen.values() if b["kader"] == code and not b.get("ouder")}
        if set(nrs) != verwacht or len(nrs) != len(set(nrs)):
            fouten.append(f"model/beheersmaatregelen.yaml: nummers wijken af van bronnen/{code}.yaml: {sorted(set(nrs) ^ verwacht)}")
    for x in bm["beheersmaatregelen"]:
        if not x.get("doel") or x.get("status") not in ("concept", "beoordeeld"):
            fouten.append(f"model/beheersmaatregelen.yaml: {x['nr']} mist een doel of heeft een ongeldige status")

    gebruikt = {b for e in eisen for b in e.get("bronnen", [])}
    gebruikt |= {b for d in dr["dreigingen"] for b in d.get("beheerst_door", [])}
    gebruikt |= {b["ouder"] for b in bronnen.values() if b.get("ouder") and b["id"] in gebruikt}
    for bid in bronnen:
        if kaders[bronnen[bid]["kader"]].get("volledig") or kaders[bronnen[bid]["kader"]].get("selectie"):
            continue
        if bid not in gebruikt and not any(bid in bronnen[x].get("koppelingen", []) for x in bronnen):
            waarschuwingen.append(f"bron {bid} wordt door geen enkele eis of dreiging gebruikt")

    # vervallen eisen blijven in eisen/ staan voor de herleidbaarheid, maar gaan niet mee naar de tool
    vervallen = [e["id"] for e in eisen if e.get("status") == "vervallen"]
    eisen = [e for e in eisen if e.get("status") != "vervallen"]
    in_gebruik = {bronnen[b]["kader"] for e in eisen for b in e["bronnen"] if b in bronnen}
    in_gebruik |= {bronnen[b]["kader"] for d in dr["dreigingen"] for b in d.get("beheerst_door", []) if b in bronnen}
    for code in [c for c, k in kaders.items() if not k.get("volledig") and c not in in_gebruik]:
        waarschuwingen.append(f"kader {code} wordt alleen nog door vervallen eisen gebruikt en gaat niet mee naar de tool")
        del kaders[code]
        bronnen = {i: b for i, b in bronnen.items() if b["kader"] != code}

    for w in waarschuwingen:
        print("  let op:", w)
    if fouten:
        print(f"{len(fouten)} fout(en) gevonden:")
        for f in fouten:
            print("  -", f)
        sys.exit(1)

    # --- omgekeerde index: welke eisen hangen aan welke bron
    per_bron = {}
    for e in eisen:
        for b in e["bronnen"]:
            per_bron.setdefault(b, []).append(e["id"])

    for st in stappen:
        st.pop("_bestand", None)
    volgorde = ["BIO2", "ISO27002", "Cbw", "Cbb", "Cbr", "InstructieICT", "ForumStd", "BesluitHTTPS", "RegIenW", "RegKGG", "RegEZK", "RegLVVN", "RegZorg", "DORA", "GV2025-532", "GV2024-1773", "UV2024-2690", "AVG", "UAVG", "IBD-BP-AVG", "Archiefwet", "Archiefbesluit", "Archiefregeling", "CRA", "AIAct", "NEN7510-1", "NEN7510-2", "NEN7512", "NEN7513", "NCS7510",
                "Wkkgz", "Begz", "BesluitLogging", "ABRO2026", "KaderABRO", "VIRBI2025", "Wvo", "AWR", "IW1990", "CADA", "Awb", "Grondwet", "Algoritmeregister", "CSIR", "NCTV-TVI", "Besluit"]
    kaders = dict(sorted(kaders.items(), key=lambda kv: volgorde.index(kv[0]) if kv[0] in volgorde else 99))
    links = yaml.safe_load((ROOT / "model" / "bronlinks.yaml").read_text(encoding="utf-8"))
    for c, k in kaders.items():
        if c in links:
            if not re.fullmatch(r"https://[^\s\"'<>]+", links[c]):
                sys.exit(f"model/bronlinks.yaml: ongeldig adres bij {c}")
            k["link"] = links[c]
        elif k["soort"] != "intern":
            sys.exit(f"model/bronlinks.yaml: geen adres voor kader {c}")
    # indeling op onderwerp: elke eis precies één keer
    onderwerpen = yaml.safe_load((ROOT / "model" / "onderwerpen.yaml").read_text(encoding="utf-8"))["onderwerpen"]
    ingedeeld = [i for o in onderwerpen for i in o["eisen"]]
    if sorted(ingedeeld) != sorted(e["id"] for e in eisen):
        sys.exit(f"model/onderwerpen.yaml: ontbreekt, onbekend of dubbel: {sorted(set(ingedeeld) ^ {e['id'] for e in eisen}) or sorted({i for i in ingedeeld if ingedeeld.count(i) > 1})}")
    # vraag H: wat de gekozen inkoopvoorwaarden al regelen
    iv = yaml.safe_load((ROOT / "model" / "inkoopvoorwaarden.yaml").read_text(encoding="utf-8"))
    eis_ids, codes_h = {e["id"] for e in eisen}, {o["waarde"] for s in stappen for q in s["vragen"] if q["sleutel"] == "inkoopvw" for o in q["opties"]}
    basis = {s["code"]: s["regels"] for s in iv["sets"]}
    for s in iv["sets"]:
        eigen = {i for r in s["regels"] for i in r["eisen"]}
        s["regels"] = s["regels"] + [r for r in basis.get(s.pop("erft", None), []) if not set(r["eisen"]) & eigen]
        if s["code"] not in codes_h:
            sys.exit(f"model/inkoopvoorwaarden.yaml: {s['code']} is geen antwoord op vraag H")
        alle = [i for r in s["regels"] for i in r["eisen"]]
        for r in s["regels"]:
            if set(r["eisen"]) - eis_ids or r["oordeel"] not in ("regelt", "lichter", "botst"):
                sys.exit(f"model/inkoopvoorwaarden.yaml: {s['code']} art. {r['artikel']}: onbekende eis of ongeldig oordeel")
            for i in r["eisen"]:
                if set(r.get("voorbeelden", {})) - {v["id"] for e in eisen if e["id"] == i for v in e.get("invulvelden", [])}:
                    sys.exit(f"model/inkoopvoorwaarden.yaml: {s['code']}: voorbeeld bij een onbekend invulveld van {i}")
        if len(alle) != len(set(alle)):
            sys.exit(f"model/inkoopvoorwaarden.yaml: {s['code']}: een eis komt dubbel voor")
    model = {
        "inkoopvoorwaarden": {"status": iv["status"], "gecontroleerd": iv["gecontroleerd"], "sets": {s["code"]: s for s in iv["sets"]}},
        "meta": {"aantal_eisen": len(eisen), "vervallen_eisen": vervallen, "aantal_bronnen": len(bronnen)},
        "categorieen": cats,
        "onderwerpen": onderwerpen,
        "regels": regels,
        "stappen": stappen,
        "kaders": kaders,
        "bronnen": bronnen,
        "eisen": eisen,
        "eisen_per_bron": per_bron,
        "abro_reikwijdte": rw,
        "dreigingen": dr,
        "duiding": duiding,
        "beheersmaatregelen": {"verwijzing": bm["verwijzing"], "bron": bm["bron"],
                               "per_nummer": {x["nr"]: {"doel": x["doel"], "status": x["status"]} for x in bm["beheersmaatregelen"]}},
    }
    model["meta"].update(versiegegevens(model))
    model["meta"]["gebouwd"] = model["meta"]["gebouwd_op"][:10]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.json").write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "data.js").write_text("window.WIZARD_DATA = " + json.dumps(model, ensure_ascii=False) + ";\n", encoding="utf-8")
    los_bestand()
    print(f"Versie {model['meta']['versie']}, code {model['meta']['code']}.")
    print(f"Duiding: {len(duiding)} normregels, waarvan {sum(1 for d in duiding.values() if d.get('biv'))} met BIV, "
          f"{sum(1 for d in duiding.values() if d.get('pve'))} met PvE-tekst en {sum(1 for d in duiding.values() if d['status'] == 'beoordeeld')} beoordeeld.")
    print(f"OK: {len(eisen)} eisen (en {len(vervallen)} vervallen), {len(bronnen)} bronnen in {len(kaders)} kaders, "
          f"{len(regels['regels'])} regels en {sum(len(s['vragen']) for s in stappen)} vragen in {len(stappen)} stappen.")


if __name__ == "__main__":
    main()
