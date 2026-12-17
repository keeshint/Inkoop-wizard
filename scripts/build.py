"""Controleert alle eisen en vragen tegen het schema en bouwt de data voor de wizard.

Gebruik:  python scripts/build.py
Uitvoer:  docs/data/eisen.json, docs/data/vragen.json en docs/data/data.js
Stopt met foutcode 1 bij een schemafout, een dubbel id of een id dat niet past bij bestandsnaam of domein.
"""
import json
import sys
from datetime import date
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data"


def laad_schema(naam):
    return Draft202012Validator(json.loads((ROOT / "schema" / naam).read_text(encoding="utf-8")))


def main():
    fouten = []
    eis_validator = laad_schema("eis.schema.json")
    vragen_validator = laad_schema("vragen.schema.json")

    eisen, ids = [], set()
    for pad in sorted((ROOT / "eisen").rglob("*.yaml")):
        rel = pad.relative_to(ROOT)
        try:
            eis = yaml.safe_load(pad.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            fouten.append(f"{rel}: geen geldige YAML ({e})")
            continue
        for fout in eis_validator.iter_errors(eis):
            plek = "/".join(str(p) for p in fout.path) or "(hele eis)"
            melding = fout.message
            if fout.validator == "not":
                melding = "een D1-eis (eigen organisatie) heeft geen vraag aan de leverancier"
            fouten.append(f"{rel}: {plek}: {melding}")
        eid = eis.get("id") if isinstance(eis, dict) else None
        if eid:
            if eid != pad.stem:
                fouten.append(f"{rel}: id {eid} komt niet overeen met bestandsnaam")
            if eid in ids:
                fouten.append(f"{rel}: id {eid} komt dubbel voor")
            if eis.get("domein") and f"-{eis['domein']}-" not in eid:
                fouten.append(f"{rel}: id {eid} past niet bij domein {eis['domein']}")
            ids.add(eid)
        eisen.append(eis)

    vragen = {}
    for pad in sorted((ROOT / "vragen").glob("*.yaml")):
        data = yaml.safe_load(pad.read_text(encoding="utf-8"))
        for fout in vragen_validator.iter_errors(data):
            fouten.append(f"{pad.relative_to(ROOT)}: {fout.message}")
        vragen.setdefault("vragen", []).extend(data.get("vragen", []))

    if fouten:
        print(f"{len(fouten)} fout(en) gevonden:")
        for f in fouten:
            print("  -", f)
        sys.exit(1)

    meta = {"gebouwd": date.today().isoformat(), "aantal_eisen": len(eisen)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "eisen.json").write_text(json.dumps({"meta": meta, "eisen": eisen}, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "vragen.json").write_text(json.dumps(vragen, ensure_ascii=False, indent=2), encoding="utf-8")
    # data.js laat de wizard ook werken als index.html direct van schijf wordt geopend
    (OUT / "data.js").write_text(
        "window.WIZARD_DATA = " + json.dumps({"meta": meta, "eisen": eisen, **vragen}, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"OK: {len(eisen)} eisen en {len(vragen.get('vragen', []))} vragen gecontroleerd en gebouwd.")


if __name__ == "__main__":
    main()
