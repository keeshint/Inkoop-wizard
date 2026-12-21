"""Leest de geconsolideerde tekst van een EU-verordening (xhtml van het Publicatiebureau) en schrijft bronnen/<CODE>.yaml.

Voor verordeningen die na publicatie zijn gewijzigd. De geconsolideerde tekst verwerkt wijzigingen en rectificaties, maar
is zelf niet juridisch bindend; authentiek zijn de besluiten in het Publicatieblad. Dat staat bij de publicatie vermeld.

Gebruik:
  curl -L -H "Accept: application/xhtml+xml" -H "Accept-Language: nld" \\
       -o aiact.xhtml https://publications.europa.eu/resource/celex/02024R1689-20260727
  python scripts/import_eu_geconsolideerd.py AIAct aiact.xhtml

Opgenomen: artikelen en bijlagen. Niet opgenomen: overwegingen en voetnoten.
Id's: <CODE>:26, <CODE>:26-lid-2, <CODE>:5-lid-1-sub-c-i, <CODE>:3-punt-1, <CODE>:4-bis, <CODE>:Bijlage-III-5-sub-a.
Een alinea na een opsomming hoort bij het lid of punt erboven en wordt daar achter geplaatst.
"""
import re
import sys
from pathlib import Path

import yaml
from lxml import html

from import_eu import Gevouwen

ROOT = Path(__file__).resolve().parent.parent
KADERS = {
    "AIAct": ("AI-verordening (Verordening (EU) 2024/1689)", "verordening",
              "Geconsolideerde tekst van 27 juli 2026 (02024R1689-20260727) van PB L 2024/1689 van 12 juli 2024, met de wijziging "
              "door Verordening (EU) 2026/1744 (PB L 2026/1744 van 24 juli 2026) en de rectificaties van 19 december 2025 en "
              "4 mei 2026. De geconsolideerde tekst is niet juridisch bindend; authentiek is het Publicatieblad"),
}
ROMEINS = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"}
SUPER = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def klas(e):
    return (e.get("class") or "").split() if isinstance(e.tag, str) else []


def schoon(t):
    t = t.replace("\u00a0", " ").replace("\u00ad", "")
    t = re.sub(r"\s*[►▼][BMC]\d*\s*|◄", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return re.sub(r"\s+([,.;:)])", r"\1", t)


def voorbewerken(boom):
    """Voetnootverwijzingen weg, machten als superscript, wijzigingsmarkeringen weg."""
    for a in list(boom.iter("a")):
        if (a.get("href") or "").startswith("#E") and a.xpath(".//span[contains(@class,'superscript')]"):
            vorig, ouder = a.getprevious(), a.getparent()
            voor = (vorig.tail if vorig is not None else ouder.text) or ""
            voor = re.sub(r"\s*\(\s*$", "", voor)
            na = re.sub(r"^\s*\)", "", a.tail or "")
            if vorig is not None:
                vorig.tail = voor + na
            else:
                ouder.text = voor + na
            a.tail = None
            ouder.remove(a)
    for s in boom.iter("span"):
        if "superscript" in klas(s):
            s.text = schoon(s.text_content()).translate(SUPER)
            if s.getprevious() is None and s.getparent().text:
                s.getparent().text = s.getparent().text.rstrip()
    for p in list(boom.iter("p")):
        if "modref" in klas(p) or "footnote" in klas(p):
            p.getparent().remove(p)


def tok(marker):
    """'1 bis.' -> ('1-bis', 'cijfer'); 'b ter)' -> ('b-ter', 'letter'); een streepje -> (None, 'streep')."""
    m = re.fullmatch(r"\(?([0-9]+|[a-z]{1,4})(?: (bis|ter|quater|quinquies|sexies))?[.)]", schoon(marker))
    if not m:
        return None, "streep"
    return m.group(1) + (f"-{m.group(2)}" if m.group(2) else ""), "cijfer" if m.group(1).isdigit() else "letter"


class Bouwer:
    def __init__(self):
        self.items, self.ids = [], set()

    def nieuw(self, item):
        if item["id"] in self.ids:
            return False
        self.ids.add(item["id"])
        self.items.append(item)
        return True

    @staticmethod
    def bij(item, tekst):
        if tekst:
            item["tekst"] = re.sub(r" +([,.;:)])", r"\1", (item.get("tekst", "") + " " + tekst).strip())

    def lijst(self, grid, ouder, bijlage):
        kol = [c for c in grid if isinstance(c.tag, str)]
        marker, inhoud = kol[0].text_content(), kol[1]
        n, soort = tok(marker)
        if n is None:
            self.bij(ouder, schoon(marker) + " " + schoon(inhoud.text_content()))
            return
        if soort == "cijfer":
            deel = f"-{n}" if bijlage else f"-punt-{n}"
            plaats = f" punt {n.replace('-', ' ')}"
        elif n in ROMEINS and re.search(r"-sub-[a-z]+(-(bis|ter|quater))?$", ouder["id"]):
            deel, plaats = f"-{n}", f" {n}"
        else:
            deel, plaats = f"-sub-{n}", f" sub {n.replace('-', ' ')}"
        item = {"id": ouder["id"] + deel, "vindplaats": ouder["vindplaats"] + plaats, "ouder": ouder["id"]}
        if not self.nieuw(item):   # tweede opsomming in hetzelfde lid: als tekst achter het lid
            self.bij(ouder, f"{schoon(marker)} {schoon(inhoud.text_content())}")
            return
        self.vul(inhoud, item, bijlage)

    def vul(self, el, item, bijlage):
        self.bij(item, schoon(el.text or ""))
        for c in el:
            if isinstance(c.tag, str):
                if "grid-list" in klas(c):
                    self.lijst(c, item, bijlage)
                elif c.tag == "div" and c.xpath(".//div[contains(@class,'grid-list')]"):
                    self.vul(c, item, bijlage)
                else:
                    self.bij(item, schoon(c.text_content()))
            self.bij(item, schoon(c.tail or ""))

    def genummerd(self, c):
        """Nummer van een lid of punt dat in een span 'no-parag' staat; haalt de span weg."""
        s = c.xpath("./span[contains(@class,'no-parag')]")
        if not s:
            return None
        n, _ = tok(s[0].text_content())
        s[0].getparent().remove(s[0])
        return n

    def artikel(self, el, code, hoofdstuk):
        nr = schoon(el.xpath("./p[contains(@class,'title-article-norm')]")[0].text_content()).replace("Artikel ", "")
        art = {"id": f"{code}:{nr.replace(' ', '-')}", "vindplaats": f"art. {nr}",
               "titel": schoon(el.xpath(".//p[contains(@class,'stitle-article-norm')]")[0].text_content()),
               "hoofdstuk": hoofdstuk}
        self.nieuw(art)
        doel = art
        for c in el:
            k = klas(c)
            if not isinstance(c.tag, str) or "title-article-norm" in k or "eli-title" in k:
                continue
            n = self.genummerd(c)
            if n:
                doel = {"id": f"{art['id']}-lid-{n}", "vindplaats": f"art. {nr} lid {n.replace('-', ' ')}", "ouder": art["id"]}
                if not self.nieuw(doel):
                    raise SystemExit(f"Dubbel lid: {doel['id']}")
                self.vul(c, doel, False)
            elif "grid-list" in k:
                self.lijst(c, doel, False)
            else:
                self.vul(c, doel, False)

    def bijlage(self, el, code):
        koppen = [schoon(p.text_content()) for p in el.xpath("./p[contains(@class,'title-annex-1')]")]
        rom = koppen[0].replace("BIJLAGE ", "")
        titel = koppen[1:] + [schoon(p.text_content()) for p in el.xpath("./p[contains(@class,'title-annex-2')]")]
        kop = {"id": f"{code}:Bijlage-{rom}", "vindplaats": f"Bijlage {rom}", "titel": " ".join(titel)}
        self.nieuw(kop)
        doel = kop
        for c in el:
            k = klas(c)
            if not isinstance(c.tag, str) or c.tag == "hr" or "title-annex-1" in k or "title-annex-2" in k:
                continue
            if "title-gr-seq-level-1" in k:
                t = schoon(c.text_content())
                m = re.match(r"(Afdeling|Deel) ([A-Z\d]+)\b", t)
                if m:
                    doel = {"id": f"{kop['id']}-{m.group(1).lower()}-{m.group(2)}",
                            "vindplaats": f"{kop['vindplaats']} {m.group(1).lower()} {m.group(2)}", "ouder": kop["id"], "titel": t}
                    if not self.nieuw(doel):
                        raise SystemExit(f"Dubbele afdeling: {doel['id']}")
                    continue
            n = self.genummerd(c)
            if n:
                item = {"id": f"{doel['id']}-{n}", "vindplaats": f"{doel['vindplaats']} punt {n.replace('-', ' ')}", "ouder": doel["id"]}
                if not self.nieuw(item):
                    raise SystemExit(f"Dubbel punt: {item['id']}")
                self.vul(c, item, True)
            elif "grid-list" in k:
                self.lijst(c, doel, True)
            else:
                self.vul(c, doel, True)


def main(code, pad):
    boom = html.fromstring(pad.read_bytes())
    voorbewerken(boom)
    b, hfd, afd, niveau = Bouwer(), None, None, ""
    n_art = n_bijl = 0
    for e in boom.iter():
        k = klas(e)
        eid = e.get("id") or "" if isinstance(e.tag, str) else ""
        if "title-division-1" in k:
            niveau = schoon(e.text_content())
        elif "title-division-2" in k:
            t = schoon(e.text_content())
            if niveau.startswith("HOOFDSTUK"):
                hfd, afd = f"{niveau.split()[1]}. {t}", None
            else:
                afd = f"Afdeling {niveau.split()[1]}. {t}"
        elif re.fullmatch(r"art_\d+[a-z]*", eid):
            b.artikel(e, code, f"{hfd} ({afd})" if afd else hfd)
            n_art += 1
        elif re.fullmatch(r"anx_[IVX]+", eid):
            b.bijlage(e, code)
            n_bijl += 1
    for it in b.items:
        if len(it.get("tekst", "")) > 80:
            it["tekst"] = Gevouwen(it["tekst"])
    naam, soort, publicatie = KADERS[code]
    data = {"kader": {"code": code, "naam": naam, "soort": soort, "publicatie": publicatie, "volledig": True}, "items": b.items}
    kop = (f"# {naam}, volledig overgenomen uit de geconsolideerde tekst; gemaakt met scripts/import_eu_geconsolideerd.py.\n"
           "# Normtekst: niet met de hand wijzigen (zie CONTRIBUTING.md). Overwegingen en voetnoten zijn niet opgenomen.\n")
    (ROOT / "bronnen" / f"{code}.yaml").write_text(
        kop + yaml.dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    print(f"{code}: {n_art} artikelen, {n_bijl} bijlagen, {len(b.items)} normregels geschreven naar bronnen/{code}.yaml")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
