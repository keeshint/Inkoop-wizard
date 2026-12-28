"""Test de inhoudelijke afspraken over de ondergrens op de gebouwde data (docs/data/model.json).

Gebruik: python scripts/build.py && python scripts/test_ondergrens.py
Stopt met foutcode 1 als een afspraak niet klopt.
"""
import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = json.loads((ROOT / "docs/data/model.json").read_text(encoding="utf-8"))
REGELS = {r["id"]: r["voorwaarde"] for r in M["regels"]["regels"]}
EISEN = {e["id"]: e for e in M["eisen"]}
ORDE = ["n1", "n2", "n3"]
TYPEN = ["cots", "maatwerk", "saas", "iaas", "managed", "ot"]
fouten = []


def voldoet(vw, w):
    if vw.get("altijd"):
        return True
    if "alle" in vw:
        return all(voldoet(x, w) for x in vw["alle"])
    if "een_van" in vw:
        return any(voldoet(x, w) for x in vw["een_van"])
    return w.get(vw["vraag"]) in vw["in"]


def selectie(**w):
    uit = set()
    for e in M["eisen"]:
        vt = e.get("van_toepassing") or {}
        if not voldoet(REGELS[e["activatie"]], w) or w["type"] not in vt.get("type", [w["type"]]):
            continue
        if ORDE.index(w["belangniveau"]) >= ORDE.index(vt.get("belang_min", "n1")):
            uit.add(e["id"])
    return uit


def eis(voorwaarde, melding):
    if not voorwaarde:
        fouten.append(melding)


BASIS = {"bio2": "nee", "cbw": "nee", "privacy": "nee", "nen7510": "nee", "abro": "nee-nee", "ai": "nee", "locatie_risico": "nee"}
BEWIJS = {"D2.MIN.04", "D2.MIN.09"}
for t, n in product(TYPEN, ORDE):
    zonder = selectie(**BASIS, type=t, belangniveau=n)
    # 1. elke zorgplichtmaatregel (Cbw art. 21 lid 3 sub a t/m j) heeft op elk niveau een leverancierseis
    for sub in "abcdefghij":
        eis(any(f"Cbw:21-lid-3-sub-{sub}" in EISEN[i]["bronnen"] for i in zonder if not i.startswith("D1")),
            f"{t} {n}: geen leverancierseis voor zorgplichtmaatregel {sub}")
    # 2. dezelfde ondergrens met en zonder Cbw en BIO2; alleen het bewijs en het weren op last van de minister verschillen
    met = selectie(**{**BASIS, "bio2": "ja", "cbw": "ess"}, type=t, belangniveau=n)
    verschil = {i for i in met ^ zonder if not i.startswith("D1")} - BEWIJS - {"D2.MIN.08", "D3.OS.01", "D3.AR.01", "D3.AR.02"}   # open standaarden en Archiefwet: alleen overheid
    eis(not verschil, f"{t} {n}: ondergrens verschilt met en zonder Cbw/BIO2: {sorted(verschil)}")
    # 3. precies één bewijseis; bij de BIO2 altijd onafhankelijk (5.20.03)
    eis(met & BEWIJS == {"D2.MIN.04"}, f"{t} {n}: BIO2-organisatie zonder onafhankelijk bewijs")
    eis(zonder & BEWIJS == ({"D2.MIN.09"} if n == "n1" else {"D2.MIN.04"}), f"{t} {n}: verkeerde bewijseis buiten de BIO2")
    # 4. opslag binnen de EU alleen eisen bij een aangetoond locatierisico, ook bij zorggegevens
    locatie = {"D2.CADA.02", "D3.CADA.01"}
    zorg = {**BASIS, "nen7510": "ja"}
    eis(not selectie(**zorg, type=t, belangniveau=n) & locatie, f"{t} {n}: locatie-eis zonder aangetoond risico")
    eis("D3.CADA.01" in selectie(**{**zorg, "locatie_risico": "ja"}, type=t, belangniveau=n), f"{t} {n}: locatie-eis ontbreekt bij aangetoond risico")
    # 5. de tekst en de verificatie van een getoonde eis horen bij het niveau
    for i in zonder | met:
        pn = EISEN[i].get("per_niveau")
        eis(not pn or n in pn or (n == "n1" and i in ("D3.S.08", "D3.P.05")), f"{i}: per_niveau mist {n}")   # quantumveilig: geen aanbeveling op laag
        eis(not EISEN[i]["verificatie"][n].lower().startswith("n.v.t"), f"{i}: getoond op {n}, maar verificatie is n.v.t.")
# 5a. een risico uit de Quickscan nationale veiligheid zet zelf geen eis aan; alleen D2.08 krijgt een aanvulling
eis(selectie(**{**BASIS, "quickscan": "risico"}, type="saas", belangniveau="n1") == selectie(**{**BASIS, "quickscan": "nee"}, type="saas", belangniveau="n1"),
    "quickscan verandert de selectie van eisen")
eis([i for i, e in EISEN.items() if any(a["als"] == "nationale_veiligheid" for a in e.get("aanvullingen", []))] == ["D2.08"], "aanvulling nationale veiligheid hoort alleen bij D2.08")
# 5b. samenvoegen, niet stapelen: bij gebruik van alle normen komt geen onderwerp dubbel voor
ONDERWERPEN = {"mfa": "8.5", "autorisaties": "8.3", "logging": "8.15", "back-up": "8.13", "configuratie": "8.9", "kwetsbaarheden": "8.8"}
MAG_SAMEN = {"kwetsbaarheden": {"D3.MIN.02", "D3.MIN.04"}, "autorisaties": {"D3.S.07", "D3.S.11"}, "logging": {"D3.S.02", "D3.S.12"}}
for t, n in product(TYPEN, ORDE):
    alles = selectie(bio2="ja", cbw="ess", privacy="bijzonder", verwerkersrol="verwerker", nen7510="ja", abro="nee-nee", ai="nee", locatie_risico="ja", type=t, belangniveau=n)
    for naam, nr in ONDERWERPEN.items():
        ids = {i for i in alles if not i.startswith("D1") and f"ISO27002:{nr}" in EISEN[i]["bronnen"]}
        eis(len(ids) == 1 or ids <= MAG_SAMEN.get(naam, set()) and ids, f"{t} {n}: onderwerp {naam} heeft geen of dubbele eisen: {sorted(ids)}")
    # een verwerking van persoonsgegevens heeft altijd een eis voor een verwerkersovereenkomst
    eis("D2.P.12" in alles, f"{t} {n}: verwerkersovereenkomst ontbreekt")
# 5c. geen wettelijke plicht van de fabrikant herhalen: een leverancierseis steunt niet alleen op de CRA of de AI-verordening
for e in M["eisen"]:
    eis(e["domein"] == "D1" or any(not b.startswith(("CRA:", "AIAct:")) for b in e["bronnen"]), f"{e['id']}: steunt alleen op een plicht van de leverancier")
for t, n in product(TYPEN, ORDE):
    eis(("D3.P.08" in selectie(**BASIS, type=t, belangniveau=n)) == (t in ("cots", "maatwerk", "ot")), f"{t} {n}: ondersteuning gedurende de gebruiksduur hoort bij elk product")
# 5d. AI: het gebruiksdoel bepaalt het risico, niet of het systeem zelf beslist
AI = {**BASIS, "bio2": "ja", "ai": "ja", "type": "saas", "belangniveau": "n1"}
adviserend_hoog = selectie(**{**AI, "ai_risico": "bijlage3", "ai_personen": "nee"})
eis({"D1.15", "D1.16", "D1.17", "D1.19", "D3.AI.02", "D3.AI.03"} <= adviserend_hoog, "adviserend AI-systeem met hoog risico mist eigen plichten of menselijk toezicht")
laag = selectie(**{**AI, "ai_risico": "nee", "ai_personen": "nee"})
eis(not {"D1.16", "D1.17", "D1.19", "D3.AI.02", "D3.AI.03"} & laag and {"D1.14", "D1.15", "D2.AI.03", "D2.AI.04"} <= laag, "verkeerde eisen bij AI zonder hoog risico")
eis("D1.17" not in selectie(**{**AI, "ai_risico": "bijlage1", "ai_personen": "nee"}), "beoordeling grondrechten hoort niet bij bijlage I")
eis({i for i in selectie(**{**AI, "ai": "onbekend"}) if ".AI." in i} == {"D2.AI.03", "D2.AI.04"}, "bij onbekend hoort alleen de opgave en het verbod op training")
eis(not {i for i in selectie(**{**AI, "ai": "nee"}) if ".AI." in i or i in ("D1.14", "D1.15", "D1.16", "D1.17", "D1.19")}, "AI-eis zonder AI")
# 5d2. veilig ontwikkelproces: maatwerk op elk niveau, standaardsoftware en OT alleen op belangniveau hoog
for t, n in product(TYPEN, ORDE):
    eis(("D2.12" in selectie(**BASIS, type=t, belangniveau=n)) == (t == "maatwerk" or t in ("cots", "ot") and n == "n3"), f"{t} {n}: ontwikkelproces op het verkeerde niveau")
# 5d3. beide kanten vragen hetzelfde bewijs: D1.04 geldt precies als D2.MIN.04 geldt
for t, n, b in product(TYPEN, ORDE, ("ja", "nee")):
    s = selectie(**{**BASIS, "bio2": b}, type=t, belangniveau=n)
    eis(("D1.04" in s) == ("D2.MIN.04" in s), f"{t} {n}: D1.04 en D2.MIN.04 spreken elkaar tegen")
# 5d4. VIRBI: leverancierseis alleen bij Dep. V van het Rijk zonder ABRO; de voorbereiding (D1.20) bij elke rubricering van het Rijk
for l, g, a in product(("rijk", "decentraal"), ("nee", "depv", "stg_c", "stg_g", "stg_zg"), ("ja", "nee-nee")):
    s = selectie(**{**BASIS, "bestuurslaag": l, "gerubriceerd": g, "abro": a}, type="saas", belangniveau="n1")
    eis(("D2.14" in s) == (l == "rijk" and g == "depv" and a == "nee-nee"), f"{l} {g} ABRO {a}: D2.14 onjuist")
    eis(("D1.20" in s) == (l == "rijk" and g != "nee"), f"{l} {g} ABRO {a}: D1.20 onjuist")
# 5d5. de quickscan nationale veiligheid hoort alleen bij overheidsorganisaties (Toolbox veilig inkopen)
for b in ("ja", "nee"):
    eis(("D1.18" in selectie(**{**BASIS, "bio2": b}, type="saas", belangniveau="n1")) == (b == "ja"), f"bio2 {b}: D1.18 onjuist")
# 5d6. sectorregelingen: alleen de zorgplichtartikelen, en elke regeling hangt aan minstens een eis
for k in ("RegIenW", "RegKGG", "RegEZK", "RegLVVN", "RegZorg"):
    eis(any(b.startswith(k + ":") for e in EISEN.values() for b in e["bronnen"]), f"{k} is aan geen eis gekoppeld")
# 5d7. DORA: elk contractelement uit art. 30 heeft een leverancierseis, op elk niveau en bij elk soort product of dienst
ART30 = [b for b in M["bronnen"] if b.startswith("DORA:30-lid-2-sub-")]
ART30K = [b for b in M["bronnen"] if b.startswith("DORA:30-lid-3-sub-")]
eis(len(ART30) == 9 and len(ART30K) == 6, "DORA art. 30 lid 2 en 3 horen 9 en 6 onderdelen te hebben")
for t, n, d in product(TYPEN, ORDE, ("gewoon", "kritiek")):
    s = {i for i in selectie(**BASIS, organisatie="privaat", dora="ja", dora_dienst=d, type=t, belangniveau=n) if not i.startswith("D1")}
    for b in ART30 + (ART30K if d == "kritiek" else []):
        eis(any(b in EISEN[i]["bronnen"] for i in s), f"{t} {n} {d}: geen leverancierseis voor {b}")
for org, d in (("privaat", "geen"), ("rijk", "kritiek")):
    s = selectie(**BASIS, organisatie=org, dora="ja", dora_dienst=d, type="saas", belangniveau="n3")
    eis(not s & {"D2.15", "D2.16"}, f"{org} {d}: DORA-eis zonder DORA")
# 5d8. Forum Standaardisatie: D1.21 en D3.OS.01 alleen bij de overheid; transporteisen dragen beide aanvullingen
for t, b in product(TYPEN, ("ja", "nee")):
    s = selectie(**{**BASIS, "bio2": b}, type=t, belangniveau="n1")
    eis(({"D1.21", "D3.OS.01"} <= s) if b == "ja" else not ({"D1.21", "D3.OS.01"} & s), f"{t} bio2 {b}: open standaarden onjuist")
for i in ("D3.S.08", "D3.P.05"):
    eis({"internet_overheid", "email_overheid", "forum_beveiliging"} <= {a["als"] for a in EISEN[i]["aanvullingen"]}, f"{i}: aanvulling Forum Standaardisatie ontbreekt")
# 5d9. zorg (NEN 7510): productgerichte zorgeisen gelden ook voor diensten; MFA, logging en noodtoegang dragen de zorgaanvulling
for t, n in product(TYPEN, ORDE):
    s = selectie(**{**BASIS, "nen7510": "ja"}, type=t, belangniveau=n)
    eis(({"D3.NEN.02", "D3.NEN.03"} <= s) == (t in ("cots", "maatwerk", "saas", "managed")), f"{t} {n}: patiëntidentificatie onjuist")
for i in ("D3.S.02", "D3.P.02", "D3.S.06", "D3.P.03", "D3.S.07", "D3.P.04", "D3.S.08", "D3.P.05", "D3.S.09", "D3.P.06"):
    eis("nen7510" in {a["als"] for a in EISEN[i].get("aanvullingen", [])}, f"{i}: aanvulling voor zorggegevens ontbreekt")
# 5d10. fiscale geheimhouding: verandert de selectie niet, vult alleen D1.02 en D2.13 aan
eis(selectie(**BASIS, organisatie="rijk", fiscaal="ja", type="saas", belangniveau="n1") == selectie(**BASIS, organisatie="rijk", fiscaal="nee", type="saas", belangniveau="n1"), "fiscale gegevens veranderen de selectie van eisen")
eis({i for i, e in EISEN.items() if any(a["als"] == "fiscaal" for a in e.get("aanvullingen", []))} == {"D1.02", "D2.13"}, "aanvulling fiscale gegevens hoort bij D1.02 en D2.13")
# 5e. een systeem op internet krijgt op elk niveau een penetratietest (BIO2 8.08.05); anders vanaf belangniveau midden
for t, n in product(TYPEN, ORDE):
    eis("D3.MIN.04" in selectie(**BASIS, internet="ja", type=t, belangniveau=n), f"{t} {n}: penetratietest ontbreekt bij een systeem op internet")
    eis(("D3.MIN.04" in selectie(**BASIS, internet="nee", type=t, belangniveau=n)) == (n != "n1"), f"{t} {n}: penetratietest zonder internet hoort vanaf belangniveau midden")
# 5f. termijnen en getallen in de tekst van een leverancierseis komen uit een norm of zijn een invulveld (besluit 24 december 2026)
import re
TOEGESTAAN = {"D3.MIN.02": "binnen een week", "D2.P.09": "binnen een maand", "D3.S.02": "5 jaar", "D3.P.02": "5 jaar"}   # BIO2 8.08.01, AVG art. 12 lid 3, Stcrt. 2019, 38007
for i, e in EISEN.items():
    if e["domein"] == "D1":
        continue
    tekst = " ".join([e["eis"], e.get("pve_tekst", "")] + list(e.get("per_niveau", {}).values()) + [a["tekst"] for a in e.get("aanvullingen", [])])
    for m in re.findall(r"\b(?:\d+|een|elke \d+) (?:uur|dagen|werkdagen|kalenderdagen|week|weken|maand|maanden|jaar)\b|\d+(?:,\d+)?%|elk halfjaar|CVSS", tekst):
        eis(m in TOEGESTAAN.get(i, ""), f"{i}: '{m}' staat in de tekst zonder bron of invulveld")
# 5f2. OT: vijf eigen eisen, alleen bij OT; de CSIR is een richtlijn en nooit de enige bron (besluit 24 december 2026)
OT = {f"D3.OT.0{i}" for i in range(1, 6)}
for t, n in product(TYPEN, ORDE):
    eis(selectie(**BASIS, type=t, belangniveau=n) & OT == (OT if t == "ot" else set()), f"{t} {n}: OT-eisen op de verkeerde plek")
eis({i for i, e in EISEN.items() if any(a["als"] == "ot" for a in e.get("aanvullingen", []))} == {"D1.02", "D3.MIN.02", "D3.P.02", "D3.P.03", "D3.P.16"}, "aanvulling OT staat bij de verkeerde eisen")
eis(not voldoet(REGELS["ot_lokaal"], {"type": "ot", "belangniveau": "n3"}), "lokale bediening met alleen een wachtwoord mag niet bij belangniveau hoog")
for i, e in EISEN.items():
    csir = [b for b in e["bronnen"] if b.startswith("CSIR:")]
    eis(not csir or len(csir) < len(e["bronnen"]), f"{i}: steunt alleen op de CSIR")
eis(sum(b["kader"] == "CSIR" for b in M["bronnen"].values()) == 203, "de CSIR hoort 203 maatregelen te hebben")
# 5f3. continuïteit van de leverancier: geen norm, dus should en nooit bij belangniveau laag (besluit 24 december 2026)
eis(EISEN["D2.17"]["moscow"] == EISEN["D2.18"]["moscow"] == "should", "D2.17 en D2.18 horen should te zijn")
eis(not {"D2.17", "D2.18"} & selectie(**BASIS, type="saas", belangniveau="n1"), "D2.17 en D2.18 horen niet bij belangniveau laag")
# 5f4. geen dubbele zinnen
for i, e in EISEN.items():
    for k in ("eis", "pve_tekst"):
        z = re.split(r"(?<=\.)\s", e.get(k) or "")
        eis(len(z) == len(set(z)), f"{i}: dubbele zin in {k}")
# 5f5. Archiefwet 2026: alleen bij de overheid, en alleen bij applicaties
AR = {"D3.AR.01", "D3.AR.02"}
for t, n in product(TYPEN, ORDE):
    eis(not selectie(**BASIS, type=t, belangniveau=n) & AR, f"{t} {n}: Archiefwet-eisen buiten de overheid")
    eis(selectie(**{**BASIS, "bio2": "ja"}, type=t, belangniveau=n) & AR == (AR if t in ("cots", "maatwerk", "saas") else set()), f"{t} {n}: Archiefwet-eisen bij de overheid")
for i in ("D3.S.04", "D2.MIN.06", "D2.P.09"):
    eis("overheid" in {a["als"] for a in EISEN[i]["aanvullingen"]}, f"{i}: aanvulling Archiefwet ontbreekt")
# 5f6. inkoopvoorwaarden: elke vergelijking hoort bij een antwoord op vraag H; het addendum bij de ARBIT heft de auditdrempel op
IV = M["inkoopvoorwaarden"]["sets"]
eis(set(IV) == {"gibit", "arbit", "arbit_cbw", "awbit", "arvodi", "ariv", "aip2022", "awvodi", "awiv"}, "onverwachte sets inkoopvoorwaarden")
oordeel = {c: {i: r["oordeel"] for r in s["regels"] for i in r["eisen"]} for c, s in IV.items()}
eis([oordeel[c]["D2.MIN.05"] for c in ("gibit", "arbit", "awbit", "arbit_cbw")] == ["botst"] * 3 + ["regelt"], "auditrecht: verkeerd oordeel bij de inkoopvoorwaarden")
eis("D3.P.08" in oordeel["arbit_cbw"], "het addendum hoort de regels van de ARBIT over te nemen")
eis([c for c, s in IV.items() for r in s["regels"] if r.get("voorbeelden")] == ["arbit_cbw"], "alleen het addendum bij de ARBIT geeft een eigen voorbeeld voor de meldtermijn")
# 5f7. verwerker of niet (vraag Ca): alleen een verwerker krijgt de verwerkersovereenkomst; rechten van betrokkenen gelden altijd bij persoonsgegevens
for rol, wel in {"verwerker": {"D2.P.09", "D2.P.12"}, "onbekend": {"D2.P.09", "D2.P.12"}, "geen": {"D2.P.09"}, "zelf": {"D2.P.09", "D2.P.13"}}.items():
    s = selectie(**{**BASIS, "privacy": "basis"}, verwerkersrol=rol, type="cots", belangniveau="n1")
    eis(s & {"D2.P.09", "D2.P.12", "D2.P.13"} == wel, f"vraag Ca {rol}: verkeerde privacy-eisen")
eis(not selectie(**BASIS, verwerkersrol="verwerker", type="cots", belangniveau="n1") & {"D2.P.09", "D2.P.12", "D2.P.13"}, "zonder persoonsgegevens geen privacy-eisen")
# 5g. geen vrijwillige toepassing van de ABRO meer; elke D1-eis over leveranciers steunt ook buiten de BIO2 op het Cbb waar dat kan
eis("abro_vrijwillig" not in {q["sleutel"] for s in M["stappen"] for q in s["vragen"]}, "vraag E5 (ABRO vrijwillig) hoort te zijn vervallen")
for i in ("D1.01", "D1.02", "D1.03", "D1.04", "D1.05", "D1.07", "D1.08", "D1.10"):
    eis(any(b.startswith(("Cbb:", "Cbw:")) for b in EISEN[i]["bronnen"]), f"{i}: grondslag uit Cbw of Cbb ontbreekt voor organisaties buiten de BIO2")
# 6. alle 21 aspecten van de impacttabel tellen mee (bijlage 2 Cbr kent geen uitzondering)
aspecten = [q for s in M["stappen"] for q in s["vragen"] if q.get("impact")]
eis(len(aspecten) == 21 and all(q["telt_mee"] for q in aspecten), "niet alle 21 aspecten van de impacttabel tellen mee")
# 6b. elke beheersmaatregel uit ISO 27002 is zichtbaar, ook zonder overheidsmaatregel (BIO2 deel 2, inleiding)
eis(len(M["beheersmaatregelen"]["per_nummer"]) == 93, "niet alle 93 beheersmaatregelen hebben een doel")
met_om = {b["ouder"] for b in M["bronnen"].values() if b["kader"] == "BIO2" and b.get("status") == "actief"}
eis(len(met_om) == 54, f"aantal beheersmaatregelen met een actieve overheidsmaatregel is {len(met_om)}, verwacht 54")
# 7. geen paginavoet van een publicatieblad in de normtekst
for b in M["bronnen"].values():
    eis("Staatscourant 2026 nr. 27679 5 augustus" not in (b.get("tekst") or ""), f"{b['id']}: paginavoet in de normtekst")

if fouten:
    print(f"{len(fouten)} fout(en):")
    for f in fouten:
        print("  -", f)
    sys.exit(1)
print(f"OK: ondergrens getest voor {len(TYPEN)} soorten product of dienst op 3 niveaus.")
