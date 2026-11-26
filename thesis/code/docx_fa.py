"""RTL Persian Word-document builder helpers (python-docx)."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FA_FONT = "Vazirmatn"
FA_FONT_FALLBACK = "Tahoma"  # widely available on Windows for the professor


def _set_rtl(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        pPr.append(bidi)
    bidi.set(qn("w:val"), "1")


def _set_run_fa(run, size=12, bold=False, color=None):
    run.font.name = FA_FONT_FALLBACK
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    # complex-script font + size + bold (what Word actually uses for Persian)
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:cs"), FA_FONT_FALLBACK)
    rFonts.set(qn("w:ascii"), FA_FONT_FALLBACK)
    rFonts.set(qn("w:hAnsi"), FA_FONT_FALLBACK)
    szCs = rPr.find(qn("w:szCs"))
    if szCs is None:
        szCs = OxmlElement("w:szCs")
        rPr.append(szCs)
    szCs.set(qn("w:val"), str(int(size * 2)))
    if bold:
        bCs = OxmlElement("w:bCs")
        rPr.append(bCs)
    rtl = OxmlElement("w:rtl")
    rtl.set(qn("w:val"), "1")
    rPr.append(rtl)


def para(doc, text, size=12, bold=False, align="right", style=None, color=None,
         space_after=6, first_line_indent=None):
    p = doc.add_paragraph(style=style)
    p.alignment = {"right": WD_ALIGN_PARAGRAPH.RIGHT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    _set_rtl(p)
    p.paragraph_format.space_after = Pt(space_after)
    if first_line_indent is not None:
        p.paragraph_format.first_line_indent = Cm(first_line_indent)
    run = p.add_run(text)
    _set_run_fa(run, size=size, bold=bold, color=color)
    return p


def heading(doc, text, level=1):
    sizes = {0: 20, 1: 16, 2: 14, 3: 12.5}
    p = para(doc, text, size=sizes.get(level, 12), bold=True,
             align="center" if level == 0 else "right", space_after=10)
    return p


def ltr_para(doc, text, size=11, align="left", mono=False, space_after=6):
    """English/LTR paragraph (e.g., formulas, code, English abstract)."""
    p = doc.add_paragraph()
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}[align]
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.name = "Consolas" if mono else "Times New Roman"
    run.font.size = Pt(size)
    return p


def fa_table(doc, header, rows, col_widths=None, size=10.5, header_size=10.5):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    # RTL table direction
    tblPr = t._tbl.tblPr
    bidiVisual = OxmlElement("w:bidiVisual")
    tblPr.append(bidiVisual)
    for j, h in enumerate(header):
        cell = t.rows[0].cells[j]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_rtl(p)
        run = p.add_run(str(h))
        _set_run_fa(run, size=header_size, bold=True)
        _shade(cell, "1F3864")
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.rows[i + 1].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _set_rtl(p)
            run = p.add_run(str(val))
            _set_run_fa(run, size=size)
    if col_widths:
        for j, w in enumerate(col_widths):
            for row in t.rows:
                row.cells[j].width = Cm(w)
    return t


def _shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_figure(doc, path, width_cm=14.5, caption=None, caption_size=10.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width_cm))
    if caption:
        para(doc, caption, size=caption_size, bold=True, align="center", space_after=12)


def new_document():
    doc = Document()
    for section in doc.sections:
        section.page_width, section.page_height = Cm(21.0), Cm(29.7)  # A4
        section.top_margin = Cm(3.0)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(3.0)
    return doc
