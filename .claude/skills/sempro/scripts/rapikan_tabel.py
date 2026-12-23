"""Rapikan tabel di docx hasil pandoc: huruf 10 pt (8,5 pt kalau kolomnya 6 atau lebih),
spasi 1, tanpa menjorok, lebar penuh proporsional, tidak memotong baris tabel lintas halaman
(cantSplit), judul kolom berulang (tblHeader), dan cegah tajuk atau gambar menggantung.
Gambar dan keterangan "Gambar N." dibuat rata tengah tanpa menjorok."""
import re
import sys
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

path = sys.argv[1] if len(sys.argv) > 1 else "tema-1/output/proposal.docx"
doc = Document(path)

# Lebar area isi A4 FDK: 21 cm - kiri 4 cm - kanan 3 cm = 14 cm = 7938 twips
USABLE_TWIPS = 7938


def set_col_widths(tbl, fractions):
    widths = [int(USABLE_TWIPS * f) for f in fractions]
    widths[-1] += USABLE_TWIPS - sum(widths)

    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(USABLE_TWIPS))
    w.set(qn("w:type"), "dxa")
    tblPr.append(w)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    # Set tblGrid
    for old_grid in tbl._tbl.findall(qn("w:tblGrid")):
        tbl._tbl.remove(old_grid)
    grid = OxmlElement("w:tblGrid")
    for wt in widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(wt))
        grid.append(gc)
    tblPr.addnext(grid)

    for row in tbl.rows:
        for i, cell in enumerate(row.cells):
            if i >= len(widths):
                continue
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(widths[i]))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def set_cell_padding(cell, top=40, bottom=40, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


for t in doc.tables:
    ncols = len(t.columns)
    ukuran = Pt(8.5) if ncols >= 6 else Pt(10)
    if ncols == 7:
        set_col_widths(t, [0.15, 0.19, 0.11, 0.19, 0.075, 0.115, 0.17])
    elif ncols == 4:
        set_col_widths(t, [0.06, 0.28, 0.30, 0.36])
    else:
        set_col_widths(t, [1.0 / ncols] * ncols)

    for r_idx, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        if not trPr.findall(qn("w:cantSplit")):
            trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0 and not trPr.findall(qn("w:tblHeader")):
            trPr.append(OxmlElement("w:tblHeader"))

        for cell in row.cells:
            set_cell_padding(cell, top=40, bottom=40, left=55, right=55)
            for p in cell.paragraphs:
                pf = p.paragraph_format
                pf.first_line_indent = Pt(0)
                pf.left_indent = Pt(0)
                pf.line_spacing = 1.05
                pf.space_before = Pt(0)
                pf.space_after = Pt(2)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = ukuran
                    r.font.name = "Times New Roman"

for p in doc.paragraphs:
    txt = p.text.strip()
    ada_gambar = bool(p._p.findall(".//" + qn("w:drawing")))
    pf = p.paragraph_format
    pf.widow_control = True

    if p.style.name.startswith("Heading"):
        pf.keep_with_next = True
    if txt.endswith(("tabel berikut.", "sebagai berikut.", "sebagai berikut:", "untuk:", "pertanyaan penelitian.")):
        pf.keep_with_next = True
    if txt.startswith(("Bagian ", "Data Responden", "Lembar Persetujuan", "Pencarian informasi secara sengaja", "Paparan informasi tidak sengaja", "Komponen ")):
        pf.keep_with_next = True
    if ada_gambar:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        pf.keep_with_next = True
    elif re.match(r"Gambar \d+\.", txt):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)

doc.save(path)
print(f"Tabel dirapikan: {len(doc.tables)}")
