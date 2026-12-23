/* Kleine schrijver voor Excel-bestanden (.xlsx), zonder externe bibliotheek. Alles gebeurt in de browser.
   maakXlsx({ eigenschappen: {titel, onderwerp, auteur, bedrijf, trefwoorden, opmerkingen},
              bladen: [{ naam, breedtes: [..], rijen: [{ stijl, cellen: [tekst, ..], stijlen: [..] }], kop: rijnummer }] }) -> Blob
   'kop' is het rijnummer (vanaf 1) van de tabelkop: die rij wordt vastgezet, krijgt een filter en komt op elke afgedrukte pagina. */
(function () {
  "use strict";
  const STIJL = { gewoon: 0, titel: 1, tussenkop: 2, kop: 3, cel: 4, vet: 5, grijs: 6, grijsvet: 7, label: 8, letop: 9, kopeigen: 10 };
  const NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const KOP = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  const x = (s) => String(s ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, "").replace(/\r\n?/g, "\n")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const kolom = (n) => { let s = ""; for (n++; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + (n - 1) % 26) + s; return s; };

  // Excel past de rijhoogte niet zelf aan bij het openen: schat het aantal regels uit de kolombreedte
  function hoogte(cellen, breedtes) {
    let regels = 1;
    cellen.forEach((c, i) => {
      const br = Math.max(4, (breedtes[i] || 10) - 1);
      regels = Math.max(regels, String(c ?? "").split("\n").reduce((n, r) => n + Math.max(1, Math.ceil(r.length * 1.08 / br)), 0));
    });
    return Math.min(409, Math.max(20, regels * 13.2 + 7));
  }

  function bladXml(b) {
    const n = b.breedtes.length;
    const rijen = b.rijen.map((r, i) => {
      const cellen = (r.cellen || []).map((c, k) => {
        const s = STIJL[(r.stijlen && r.stijlen[k]) || r.stijl || "cel"]; const ref = kolom(k) + (i + 1);
        return c === "" || c == null ? `<c r="${ref}" s="${s}"/>` : `<c r="${ref}" s="${s}" t="inlineStr"><is><t xml:space="preserve">${x(String(c).slice(0, 32767))}</t></is></c>`;
      }).join("");
      const h = r.hoogte || (r.stijl === "titel" ? 28 : hoogte(r.cellen || [], b.breedtes));
      return `<row r="${i + 1}" ht="${h.toFixed(1)}" customHeight="1">${cellen}</row>`;
    }).join("");
    const pane = b.kop ? `<pane ${b.vast ? `xSplit="${b.vast}" ` : ""}ySplit="${b.kop}" topLeftCell="${kolom(b.vast || 0)}${b.kop + 1}" activePane="${b.vast ? "bottomRight" : "bottomLeft"}" state="frozen"/>` : "";
    return `${KOP}<worksheet xmlns="${NS}"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView showGridLines="0" workbookViewId="0">${pane}</sheetView></sheetViews>`
      + `<sheetFormatPr defaultRowHeight="15"/><cols>${b.breedtes.map((w, i) => `<col min="${i + 1}" max="${i + 1}" width="${w}" customWidth="1"/>`).join("")}</cols>`
      + `<sheetData>${rijen}</sheetData>${b.kop ? `<autoFilter ref="A${b.kop}:${kolom(n - 1)}${Math.max(b.kop, b.rijen.length)}"/>` : ""}`
      + `<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/><pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/>`
      + `<headerFooter><oddFooter>&amp;L${x(x(b.naam))}&amp;RPagina &amp;P van &amp;N</oddFooter></headerFooter></worksheet>`;
  }

  const lijn = '<left style="thin"><color rgb="FFD5DAE6"/></left><right style="thin"><color rgb="FFD5DAE6"/></right><top style="thin"><color rgb="FFD5DAE6"/></top><bottom style="thin"><color rgb="FFD5DAE6"/></bottom><diagonal/>';
  const uitl = (wrap) => `<alignment horizontal="left" vertical="center"${wrap ? ' wrapText="1"' : ""}/>`;
  const xf = (font, fill, border, wrap) => `<xf numFmtId="0" fontId="${font}" fillId="${fill}" borderId="${border}" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">${uitl(wrap)}</xf>`;
  const STIJLEN = `${KOP}<styleSheet xmlns="${NS}">
<fonts count="5"><font><sz val="10"/><name val="Arial"/></font><font><b/><sz val="16"/><color rgb="FF162F65"/><name val="Arial"/></font><font><b/><sz val="12"/><color rgb="FF162F65"/><name val="Arial"/></font><font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Arial"/></font><font><b/><sz val="10"/><name val="Arial"/></font></fonts>
<fills count="6"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF162F65"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFEEF1F8"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFF6E0"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FF8A4B08"/></patternFill></fill></fills>
<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border>${lijn}</border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="11">${xf(0, 0, 0, true)}${xf(1, 0, 0, false)}${xf(2, 0, 0, false)}${xf(3, 2, 1, true)}${xf(0, 0, 1, true)}${xf(4, 0, 1, true)}${xf(0, 3, 1, true)}${xf(4, 3, 1, true)}${xf(4, 0, 0, true)}${xf(0, 4, 1, true)}${xf(3, 5, 1, true)}</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`;

  // ---------- zip zonder compressie ----------
  const CRC = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
  const crc32 = (d) => { let c = 0xFFFFFFFF; for (let i = 0; i < d.length; i++) c = CRC[(c ^ d[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  function zip(bestanden) {
    const enc = new TextEncoder(); const nu = new Date();
    const tijd = nu.getHours() << 11 | nu.getMinutes() << 5 | nu.getSeconds() >> 1; const dag = (nu.getFullYear() - 1980) << 9 | (nu.getMonth() + 1) << 5 | nu.getDate();
    const delen = [], index = []; let plek = 0;
    const kopje = (sig, extra, velden) => { const b = new DataView(new ArrayBuffer(extra)); b.setUint32(0, sig, true); velden.forEach(([o, w, v]) => w === 2 ? b.setUint16(o, v, true) : b.setUint32(o, v, true)); return new Uint8Array(b.buffer); };
    for (const [naam, tekst] of bestanden) {
      const nm = enc.encode(naam), d = enc.encode(tekst), c = crc32(d);
      delen.push(kopje(0x04034b50, 30, [[4, 2, 20], [6, 2, 0x800], [10, 2, tijd], [12, 2, dag], [14, 4, c], [18, 4, d.length], [22, 4, d.length], [26, 2, nm.length]]), nm, d);
      index.push(kopje(0x02014b50, 46, [[4, 2, 20], [6, 2, 20], [8, 2, 0x800], [12, 2, tijd], [14, 2, dag], [16, 4, c], [20, 4, d.length], [24, 4, d.length], [28, 2, nm.length], [42, 4, plek]]), nm);
      plek += 30 + nm.length + d.length;
    }
    const grootte = index.reduce((n, d) => n + d.length, 0);
    return new Blob([...delen, ...index, kopje(0x06054b50, 22, [[8, 2, bestanden.length], [10, 2, bestanden.length], [12, 4, grootte], [16, 4, plek]])],
      { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
  }

  window.maakXlsx = function ({ eigenschappen: e, bladen }) {
    const nu = new Date().toISOString().slice(0, 19) + "Z"; const REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
    const titels = bladen.map((b, i) => b.kop ? `<definedName name="_xlnm.Print_Titles" localSheetId="${i}">'${x(b.naam)}'!$${b.kop}:$${b.kop}</definedName>` : "").join("");
    return zip([
      ["[Content_Types].xml", `${KOP}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>${bladen.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join("")}</Types>`],
      ["_rels/.rels", `${KOP}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="xl/workbook.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="${REL}/extended-properties" Target="docProps/app.xml"/></Relationships>`],
      ["docProps/core.xml", `${KOP}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>${x(e.titel)}</dc:title><dc:subject>${x(e.onderwerp)}</dc:subject><dc:creator>${x(e.auteur)}</dc:creator><cp:keywords>${x(e.trefwoorden)}</cp:keywords><dc:description>${x(e.opmerkingen)}</dc:description><dcterms:created xsi:type="dcterms:W3CDTF">${nu}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">${nu}</dcterms:modified></cp:coreProperties>`],
      ["docProps/app.xml", `${KOP}<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Microsoft Excel</Application><Company>${x(e.bedrijf)}</Company></Properties>`],
      ["xl/workbook.xml", `${KOP}<workbook xmlns="${NS}" xmlns:r="${REL}"><sheets>${bladen.map((b, i) => `<sheet name="${x(b.naam)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets>${titels ? `<definedNames>${titels}</definedNames>` : ""}</workbook>`],
      ["xl/_rels/workbook.xml.rels", `${KOP}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${bladen.map((_, i) => `<Relationship Id="rId${i + 1}" Type="${REL}/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join("")}<Relationship Id="rId${bladen.length + 1}" Type="${REL}/styles" Target="styles.xml"/></Relationships>`],
      ["xl/styles.xml", STIJLEN],
      ...bladen.map((b, i) => [`xl/worksheets/sheet${i + 1}.xml`, bladXml(b)])
    ]);
  };
})();
