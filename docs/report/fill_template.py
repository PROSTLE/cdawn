"""Pour docs/report/STAGE2_REPORT.md into the organisers' Stage 2 report template (.docx), keeping their cover page,
headings, fonts and table look.

    python fill_template.py <template.docx> <out.docx>        (run from the repository root; needs python-docx)

The template is the organisers' document and is never committed (CLAUDE.md §3 rule 9); keep it in ../organiser_docs/
and write the output outside the repository. For each template heading (1. … 16., 2.1 …, the checklist, Appendix A)
the template's guidance text and "[ … ]" placeholders are removed and the draft's section is inserted in their place.
The template's §7 and §10 tables are replaced by the draft's (same look); the cover and checklist tables are filled.
Every "[TO FILL …]" is highlighted yellow. Figures come from docs/report/figures/.
"""
import copy, re, sys
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches, Emu
from docx.table import Table
from docx.text.paragraph import Paragraph

MD = Path("docs/report/STAGE2_REPORT.md")
FIGDIR = Path("docs/report")
FONT, NAVY, GREY, BAND = "Verdana", "1F3864", RGBColor(0x59, 0x59, 0x59), "F2F6FC"
TABLE_W = 9285          # dxa, the template's own table width
FIG_WIDTH = {"fig3_pivot_line_schematic.png": 4.6, "fig10_uavsim_tracks_rcomm100.png": 4.6,
             "fig1_system_architecture.png": 6.4, "fig2_software_modules.png": 6.4}


# ------------------------------------------------------------------ markdown → sections and blocks
def sections(md):
    out, key = {}, None
    for line in md.splitlines():
        m = re.match(r"^(##|###) (.*)$", line)
        if m:
            t = m.group(2).strip()
            n = re.match(r"^(\d+(?:\.\d+)?)\.?\s", t)
            key = n.group(1) if n else ("Cover" if t == "Cover" else "Checklist" if t.startswith("Stage 2 Submission")
                                        else "Appendix A" if t.startswith("Appendix A") else t)
            out[key] = []
            continue
        if key is not None:
            out[key].append(line)
    return out


def blocks(lines):
    """Lines → blocks: ('p', text) ('bullet', text, level) ('num', n, text) ('table', rows) ('code', lines) ('fig', path, rest) ('cap', text)."""
    out, para, item, table, code = [], [], None, [], None

    def flush():
        nonlocal para, item, table
        if para:
            out.append(("p", " ".join(para))); para = []
        if item:
            out.append(item); item = None
        if table:
            out.append(("table", table)); table = []

    for raw in lines:
        s = raw.strip()
        if code is not None:
            if s.startswith("```"):
                out.append(("code", code)); code = None
            else:
                code.append(s)
            continue
        if s.startswith("```"):
            flush(); code = []; continue
        if s.startswith(">") or s == "---" or s.startswith("[Word count"):
            flush(); continue
        if not s:
            flush(); continue
        if s.startswith("|"):
            if para or item:
                flush()
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                table.append(cells)
            continue
        fig = re.match(r"^(?:- )?\*\*\[Insert Figure[^`]*`(figures/[^`]+)`\]\*\*\s*(.*)$", s)
        if fig:
            flush(); out.append(("fig", fig.group(1), fig.group(2))); continue
        if s.startswith("*Figure") and s.endswith("*") or (s.startswith("*Figure") and not s.endswith("*")):
            flush(); para = [s]; out.append(("cap_start",)); continue
        b = re.match(r"^(\s*)- (.*)$", raw)
        n = re.match(r"^(\s*)(\d+)\. (.*)$", raw)
        if b:
            flush(); item = ("bullet", b.group(2), 1 if len(b.group(1)) >= 2 else 0); continue
        if n:
            flush(); item = ("num", n.group(2), n.group(3)); continue
        if item and raw.startswith(" "):
            item = item[:-1] + (item[-1] + " " + s,) if item[0] == "num" else (item[0], item[1] + " " + s, item[2]); continue
        if item:
            flush()
        if re.match(r"^\[\d+\] ", s) or s.startswith("[TO FILL: check each reference"):
            flush()
        para.append(s)
    flush()
    # merge caption markers
    res, cap = [], False
    for b_ in out:
        if b_[0] == "cap_start":
            cap = True; continue
        if cap and b_[0] == "p":
            res.append(("cap", b_[1].strip("*"))); cap = False; continue
        res.append(b_)
    return res


# ------------------------------------------------------------------ runs
TOKEN = re.compile(r"(\[TO FILL[^\]]*\]|\*\*.+?\*\*|(?<![\w*])\*[^*\s][^*]*?\*(?!\*)|`[^`]+`|\\\*)")


def add_runs(p, text, size=10, bold=False, italic=False, color=None):
    pos = 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            _run(p, text[pos:m.start()], size, bold, italic, color)
        tok = m.group(0)
        if tok.startswith("[TO FILL"):
            r = _run(p, tok.replace("`", ""), size, True, italic, color)
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif tok.startswith("**"):
            add_runs(p, tok[2:-2], size, True, italic, color)
        elif tok.startswith("`"):
            _run(p, tok[1:-1], size - 1, bold, italic, color, mono=True)
        elif tok == "\\*":
            _run(p, "*", size, bold, italic, color)
        else:
            add_runs(p, tok[1:-1], size, bold, True, color)
        pos = m.end()
    if pos < len(text):
        _run(p, text[pos:], size, bold, italic, color)


def _run(p, t, size, bold, italic, color, mono=False):
    r = p.add_run(t)
    f = r.font
    f.name = "Courier New" if mono else FONT
    r._element.rPr.rFonts.set(qn("w:eastAsia"), f.name)
    f.size = Pt(size); f.bold = bold or None; f.italic = italic or None
    if color is not None:
        f.color.rgb = color
    return r


# ------------------------------------------------------------------ element builders (inserted after an anchor)
class Cursor:
    def __init__(self, doc, anchor):
        self.doc, self.anchor = doc, anchor

    def _place(self, el):
        self.anchor.addnext(el); self.anchor = el

    def para(self, text="", size=10, align=None, indent=None, hanging=None, italic=False, after=120, color=None, bold=False):
        p = Paragraph(OxmlElement("w:p"), self.doc._body)
        self._place(p._p)
        pf = p.paragraph_format
        pf.space_after = Pt(after / 20); pf.space_before = Pt(0)
        if align:
            p.alignment = align
        if indent is not None:
            pf.left_indent = Inches(indent)
        if hanging is not None:
            pf.first_line_indent = Inches(-hanging)
        add_runs(p, text, size, bold, italic, color)
        return p

    def image(self, path, width_in):
        p = self.para(align=WD_ALIGN_PARAGRAPH.CENTER, after=60)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Inches(width_in))
        return p

    def code(self, lines):
        for i, l in enumerate(lines):
            p = self.para(after=0 if i < len(lines) - 1 else 120, indent=0.35)
            _run(p, l, 8.5, False, False, None, mono=True)
            sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "F3F4F6")
            p._p.get_or_add_pPr().append(sh)

    def table(self, rows):
        ncol = max(len(r) for r in rows)
        rows = [r + [""] * (ncol - len(r)) for r in rows]
        size = 9 if ncol <= 3 else 8 if ncol <= 5 else 7.5
        if self.anchor.tag == qn("w:p"):
            Paragraph(self.anchor, self.doc._body).paragraph_format.keep_with_next = True
        t = self.doc.add_table(rows=len(rows), cols=ncol)
        self._place(t._tbl)
        # widths from content length (sqrt so long text does not starve short columns)
        lens = [max(len(re.sub(r"[*`]", "", r[c])) for r in rows) ** 0.6 + 3 for c in range(ncol)]
        widths = [int(TABLE_W * l / sum(lens)) for l in lens]
        # no column narrower than its longest word (about 80 dxa per character at 7.5-9 pt Verdana, bold header)
        words = [max((len(w) for r in rows for w in re.sub(r"[*`]", "", r[c]).split()), default=4) for c in range(ncol)]
        mins = [min(int(w * 112 * size / 8) + 160, TABLE_W // 2) for w in words]
        for _ in range(5):
            short = [j for j in range(ncol) if widths[j] < mins[j]]
            if not short:
                break
            need = sum(mins[j] - widths[j] for j in short)
            rest = [j for j in range(ncol) if j not in short]
            pool = sum(widths[j] for j in rest)
            for j in short:
                widths[j] = mins[j]
            for j in rest:
                widths[j] = int(widths[j] - need * widths[j] / pool)
        tblPr = t._tbl.tblPr
        lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
        tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), str(TABLE_W)); tw.set(qn("w:type"), "dxa"); tblPr.append(tw)
        grid = t._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(w))
        for i, r in enumerate(rows):
            for j, txt in enumerate(r):
                cell = t.cell(i, j)
                tcPr = cell._tc.get_or_add_tcPr()
                w = OxmlElement("w:tcW"); w.set(qn("w:w"), str(widths[j])); w.set(qn("w:type"), "dxa"); tcPr.append(w)
                bd = OxmlElement("w:tcBorders")
                for side in ("top", "left", "bottom", "right"):
                    e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "5"); e.set(qn("w:color"), "000000")
                    bd.append(e)
                tcPr.append(bd)
                sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto")
                sh.set(qn("w:fill"), NAVY if i == 0 else (BAND if i % 2 == 0 else "FFFFFF")); tcPr.append(sh)
                mar = OxmlElement("w:tcMar")
                for side, v in (("top", 40), ("left", 70), ("bottom", 40), ("right", 70)):
                    e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); mar.append(e)
                tcPr.append(mar)
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                if len(rows) <= 12:
                    p.paragraph_format.keep_with_next = True
                add_runs(p, txt, size, bold=(i == 0), color=RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else None)
            if i == 0:
                trPr = t.rows[0]._tr.get_or_add_trPr()
                h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)
        self.para(after=60)

    def render(self, bl):
        for b in bl:
            k = b[0]
            if k == "p":
                self.para(b[1])
            elif k == "bullet":
                ind = 0.3 + 0.3 * b[2]
                self.para(("•\t" if b[2] == 0 else "–\t") + b[1], indent=ind, hanging=0.2, after=60)
            elif k == "num":
                self.para(f"{b[1]}.\t{b[2]}", indent=0.3, hanging=0.25, after=60)
            elif k == "table":
                self.table(b[1])
            elif k == "code":
                self.code(b[1])
            elif k == "fig":
                path = FIGDIR / b[1]
                self.image(path, FIG_WIDTH.get(path.name, 6.2))
                if b[2]:
                    self.para(b[2], size=9, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, color=GREY)
            elif k == "cap":
                self.para(b[1], size=9, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, color=GREY, after=160)


# ------------------------------------------------------------------ template walk
def heading_key(p):
    t = p.text.strip()
    if not t or not p.style.name.startswith("Heading"):
        return None
    m = re.match(r"^(\d+(?:\.\d+)?)\.?\s", t)
    if m:
        return m.group(1)
    if t.startswith("Stage 2 Submission"):
        return "Checklist"
    if t.startswith("Appendix A"):
        return "Appendix A"
    return None


def md_table(lines):
    return next((b[1] for b in blocks(lines) if b[0] == "table"), [])


def fill_cell(cell, text, size=10):
    p = cell.paragraphs[0]
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    add_runs(p, text, size)


def main(template, out):
    md = sections(MD.read_text())
    doc = docx.Document(template)
    body = doc.element.body
    els = list(body.iterchildren())
    tables = [Table(e, doc) for e in els if e.tag == qn("w:tbl")]

    # cover table: label → value
    cover = {r[0]: r[1] for r in md_table(md["Cover"])[1:]}
    for row in tables[0].rows:
        lab = row.cells[0].text.strip()
        if lab in cover:
            fill_cell(row.cells[1], cover[lab])

    # checklist table: deliverable → notes
    chk = {r[1]: r[2] for r in md_table(md["Checklist"])[1:]}
    for row in tables[3].rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = True
    for row in tables[3].rows[1:]:
        d = row.cells[1].text.strip()
        if d in chk:
            fill_cell(row.cells[2], chk[d], 9)

    # walk headings; drop guidance/placeholders (and the template's §7/§10 tables) until the next heading
    keep_tables = {tables[0]._tbl, tables[3]._tbl}
    heads = []
    for e in els:
        if e.tag == qn("w:p"):
            k = heading_key(Paragraph(e, doc))
            if k:
                heads.append((k, e))
    for k, h in heads:
        Paragraph(h, doc).paragraph_format.keep_with_next = True
        nxt = h.getnext()
        while nxt is not None and nxt.tag != qn("w:sectPr"):
            if nxt.tag == qn("w:p"):
                p = Paragraph(nxt, doc)
                if p.style.name.startswith("Heading"):
                    break
            elif nxt.tag == qn("w:tbl") and nxt in keep_tables:
                break
            cur, nxt = nxt, nxt.getnext()
            body.remove(cur)
        if k == "Checklist":
            # the checklist's own intro stays: re-add the organisers' instruction line in our words
            Cursor(doc, h).para("Every item confirmed before submitting by e-mail to the organisers' address on or before "
                                "02 December 2026.", size=9, italic=True, color=GREY)
            continue
        if k in md:
            Cursor(doc, h).render(blocks(md[k]))

    # "Contents": a static list of the section titles (the template has no contents field)
    for e in els:
        if e.tag == qn("w:p") and Paragraph(e, doc).text.strip() == "Contents":
            c = Cursor(doc, e)
            for k, h in heads:
                if "." not in k and k not in ("Checklist",):
                    c.para(Paragraph(h, doc).text.strip(), size=10, after=40, indent=0.2)
            break
    doc.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
