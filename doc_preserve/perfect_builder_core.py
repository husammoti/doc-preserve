"""
Core Builder Utilities for Fixed-Layout A4 Document Preservation.
Provides clean A4 academic examination and structured form layout helpers matching physical scans:
- Exact ISO A4 dimensions (8.27 x 11.69 in, 210 x 297 mm)
- Primary font: Times New Roman (classic serif print layout)
- 0.5pt crisp solid black borders, zero web gray shading
- Top-aligned vertical alignment in table content rows matching physical sheets
- Explicit row heights (<w:trHeight w:hRule="atLeast"/>) so tables fill the A4 page cleanly
- Fixed OpenXML tblGrid, tblLayout=fixed, explicit tblW at index 0, and per-cell tcW
- Header helpers with right-aligned tab stops and 8-digit registration number box grid
"""
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

FONT_NAME = "Times New Roman"
A4_WIDTH = Inches(8.267)    # 210 mm
A4_HEIGHT = Inches(11.692)  # 297 mm
PRINTABLE_WIDTH_IN = 6.87   # with 0.70 in left/right margins


def setup_a4_page(doc, top=0.50, bottom=0.60, left=0.70, right=0.70):
    """Calibrates document to exact ISO A4 dimensions with print-ready margins."""
    for s in doc.sections:
        s.page_width = A4_WIDTH
        s.page_height = A4_HEIGHT
        s.top_margin = Inches(top)
        s.bottom_margin = Inches(bottom)
        s.left_margin = Inches(left)
        s.right_margin = Inches(right)


def set_table_borders(table, color="000000", sz="4"):
    """Enforces crisp, solid black borders on all outer and inner grid lines."""
    tblPr = table._tbl.tblPr
    tblBorders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>\n'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'</w:tblBorders>'
    )
    tblPr.append(tblBorders)


def set_cell_margins(cell, top=15, bottom=15, left=25, right=25):
    """Set inner cell padding in dxa (1 pt = 20 dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def set_row_cant_split(row):
    """Ensures table row does not split across pages."""
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement('w:cantSplit'))


def set_row_height(row, height_in, h_rule="atLeast"):
    """Sets explicit row height in dxa with atLeast rule so row expands if needed but never collapses."""
    trPr = row._tr.get_or_add_trPr()
    for old in trPr.findall(qn('w:trHeight')):
        trPr.remove(old)
    h_dxa = int(height_in * 1440)
    trPr.append(parse_xml(f'<w:trHeight {nsdecls("w")} w:val="{h_dxa}" w:hRule="{h_rule}"/>'))


def add_top_header_line(doc, left_text, right_text, is_bold=True, size=9.5, bottom_border=False, space_before=0, space_after=2):
    """Creates full-width top header line with exact right-aligned tab stop."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.tab_stops.add_tab_stop(Inches(PRINTABLE_WIDTH_IN), WD_TAB_ALIGNMENT.RIGHT)

    r_left = p.add_run(left_text + "\t")
    r_left.font.name = FONT_NAME
    r_left.font.size = Pt(size)
    r_left.bold = is_bold
    r_left.font.color.rgb = RGBColor(0, 0, 0)

    r_right = p.add_run(right_text)
    r_right.font.name = FONT_NAME
    r_right.font.size = Pt(size)
    r_right.bold = is_bold
    r_right.font.color.rgb = RGBColor(0, 0, 0)

    if bottom_border:
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="000000"/></w:pBdr>')
        pPr.append(pBdr)

    return p


def add_header_p(doc, text, align=WD_ALIGN_PARAGRAPH.CENTER, is_bold=False, size=9.5, space_before=0, space_after=1):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(text)
    run.font.name = FONT_NAME
    run.font.size = Pt(size)
    run.bold = is_bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def add_instruction(doc, num, text, size=8.0):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0.5)
    p.paragraph_format.line_spacing = 1.05
    r1 = p.add_run(f"{num}. ")
    r1.font.name = FONT_NAME
    r1.font.size = Pt(size)
    r2 = p.add_run(text)
    r2.font.name = FONT_NAME
    r2.font.size = Pt(size)


def add_reg_no_box(doc):
    """
    Creates a right-aligned 8-digit Reg.No. input box grid:
    | Reg.No. | [1] | [2] | [3] | [4] | [5] | [6] | [7] | [8] |
    """
    col_widths = [0.75] + [0.22] * 8  # 9 columns total
    widths_dxa = [int(w * 1440) for w in col_widths]
    total_w = sum(widths_dxa)

    table = doc.add_table(rows=1, cols=9)
    table.alignment = WD_TABLE_ALIGNMENT.RIGHT
    table.autofit = False

    tblPr = table._tbl.tblPr
    for old_w in tblPr.findall(qn('w:tblW')):
        tblPr.remove(old_w)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    set_table_borders(table, color="000000", sz="4")

    tblGrid = table._tbl.tblGrid
    for col in list(tblGrid.gridCol_lst):
        tblGrid.remove(col)
    for w in widths_dxa:
        tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{w}"/>'))

    row = table.rows[0]
    set_row_cant_split(row)
    set_row_height(row, 0.24, h_rule="atLeast")

    for c_idx, cell in enumerate(row.cells):
        cell.width = Inches(col_widths[c_idx])
        tcPr = cell._tc.get_or_add_tcPr()
        for old_tcW in list(tcPr.findall(qn('w:tcW'))):
            tcPr.remove(old_tcW)
        tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{widths_dxa[c_idx]}" w:type="dxa"/>'))
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    cell0 = table.cell(0, 0)
    cell0.text = "Reg.No."
    cell0.paragraphs[0].runs[0].font.name = FONT_NAME
    cell0.paragraphs[0].runs[0].font.size = Pt(8.5)
    cell0.paragraphs[0].runs[0].bold = True
    cell0.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_cell_margins(cell0, top=4, bottom=4, left=6, right=6)

    for i in range(1, 9):
        cell_i = table.cell(0, i)
        set_cell_margins(cell_i, top=4, bottom=4, left=4, right=4)


def add_borderless_metadata(doc, rows_data):
    """Creates a clean 2-column metadata table without borders (Times New Roman)."""
    col_widths = [3.43, 3.43]
    widths_dxa = [int(w * 1440) for w in col_widths]
    total_w_dxa = sum(widths_dxa)

    table = doc.add_table(rows=len(rows_data), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    tblPr = table._tbl.tblPr
    for old_w in tblPr.findall(qn('w:tblW')):
        tblPr.remove(old_w)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    tblGrid = table._tbl.tblGrid
    for col in list(tblGrid.gridCol_lst):
        tblGrid.remove(col)
    for w in widths_dxa:
        tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{w}"/>'))

    for c_idx, w in enumerate(col_widths):
        table.columns[c_idx].width = Inches(w)

    for r_idx, row in enumerate(rows_data):
        row_obj = table.rows[r_idx]
        set_row_cant_split(row_obj)
        for c_idx in range(2):
            val = row[c_idx] if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            cell.width = Inches(col_widths[c_idx])
            cell.text = str(val).strip()

            tcPr = cell._tc.get_or_add_tcPr()
            for old_tcW in list(tcPr.findall(qn('w:tcW'))):
                tcPr.remove(old_tcW)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{widths_dxa[c_idx]}" w:type="dxa"/>'))

            set_cell_margins(cell, top=3, bottom=3, left=6, right=6)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            for r in p.runs:
                r.font.name = FONT_NAME
                r.font.size = Pt(8.5)


def create_table_grid(doc, rows_data, col_widths=None, header_rows=1, align=WD_TABLE_ALIGNMENT.CENTER, font_size=8.5, pad_v=8, pad_h=12, col_alignments=None, row_heights=None):
    """
    Creates a fixed-layout bordered table with explicit tblLayout=fixed, explicit tblW
    at index 0, tblGrid, per-cell tcW, and explicit row heights (<w:trHeight w:hRule="atLeast"/>).
    Header rows are vertically centered; content rows are top-aligned.
    """
    r_count = len(rows_data)
    c_count = max(len(r) for r in rows_data) if r_count else 0
    if r_count == 0 or c_count == 0:
        return None
    table = doc.add_table(rows=r_count, cols=c_count)
    table.alignment = align
    table.autofit = False

    if col_widths:
        widths_dxa = [int(w * 1440) for w in col_widths]
    else:
        widths_dxa = [int(PRINTABLE_WIDTH_IN / c_count * 1440)] * c_count
    total_w_dxa = sum(widths_dxa)

    tblPr = table._tbl.tblPr
    for old_w in tblPr.findall(qn('w:tblW')):
        tblPr.remove(old_w)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    set_table_borders(table, color="000000", sz="4")

    tblGrid = table._tbl.tblGrid
    for col in list(tblGrid.gridCol_lst):
        tblGrid.remove(col)
    for w in widths_dxa:
        tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{w}"/>'))

    for c_idx in range(c_count):
        table.columns[c_idx].width = Inches(col_widths[c_idx]) if col_widths else Inches(PRINTABLE_WIDTH_IN / c_count)

    for r_idx, row in enumerate(rows_data):
        row_obj = table.rows[r_idx]
        set_row_cant_split(row_obj)

        if row_heights and r_idx < len(row_heights):
            set_row_height(row_obj, row_heights[r_idx], h_rule="atLeast")

        for c_idx in range(c_count):
            val = row[c_idx] if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            cell.width = Inches(col_widths[c_idx]) if col_widths else Inches(PRINTABLE_WIDTH_IN / c_count)
            cell.text = str(val).strip()

            if r_idx < header_rows:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            else:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP

            tcPr = cell._tc.get_or_add_tcPr()
            for old_tcW in list(tcPr.findall(qn('w:tcW'))):
                tcPr.remove(old_tcW)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{widths_dxa[c_idx]}" w:type="dxa"/>'))

            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=pad_h, right=pad_h)

            p_align = WD_ALIGN_PARAGRAPH.CENTER
            if col_alignments and c_idx < len(col_alignments):
                p_align = col_alignments[c_idx]

            for p in cell.paragraphs:
                p.alignment = p_align
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0.5)
                p.paragraph_format.line_spacing = 1.05
                for r in p.runs:
                    r.font.name = FONT_NAME
                    r.font.size = Pt(font_size)
                    r.font.color.rgb = RGBColor(0, 0, 0)
                    if r_idx < header_rows:
                        r.bold = True

    return table


def add_nested_table_to_cell(cell, rows_data, col_widths=None, header_rows=1, font_size=8.0, pad_v=4, pad_h=10):
    """
    Embeds a bordered nested table with explicit tblLayout=fixed, explicit tblW at index 0,
    tblGrid, and per-cell tcW in Word XML to prevent column squishing.
    """
    r_count = len(rows_data)
    c_count = max(len(r) for r in rows_data) if r_count else 0
    if r_count == 0 or c_count == 0:
        return None
    nested = cell.add_table(rows=r_count, cols=c_count)
    nested.alignment = WD_TABLE_ALIGNMENT.CENTER
    nested.autofit = False

    if col_widths:
        widths_dxa = [int(w * 1440) for w in col_widths]
    else:
        widths_dxa = [int(4.5 / c_count * 1440)] * c_count
    total_w_dxa = sum(widths_dxa)

    tblPr = nested._tbl.tblPr
    for old_w in tblPr.findall(qn('w:tblW')):
        tblPr.remove(old_w)
    tblPr.insert(0, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    set_table_borders(nested, color="000000", sz="4")

    tblGrid = nested._tbl.tblGrid
    for col in list(tblGrid.gridCol_lst):
        tblGrid.remove(col)
    for w in widths_dxa:
        tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{w}"/>'))

    for c_idx in range(c_count):
        nested.columns[c_idx].width = Inches(col_widths[c_idx]) if col_widths else Inches(4.5 / c_count)

    for r_idx, row in enumerate(rows_data):
        row_obj = nested.rows[r_idx]
        set_row_cant_split(row_obj)
        for c_idx in range(c_count):
            val = row[c_idx] if c_idx < len(row) else ""
            n_cell = nested.cell(r_idx, c_idx)
            n_cell.width = Inches(col_widths[c_idx]) if col_widths else Inches(4.5 / c_count)
            n_cell.text = str(val).strip()
            n_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

            tcPr = n_cell._tc.get_or_add_tcPr()
            for old_tcW in list(tcPr.findall(qn('w:tcW'))):
                tcPr.remove(old_tcW)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{widths_dxa[c_idx]}" w:type="dxa"/>'))

            set_cell_margins(n_cell, top=pad_v, bottom=pad_v, left=pad_h, right=pad_h)

            for p in n_cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                for r in p.runs:
                    r.font.name = FONT_NAME
                    r.font.size = Pt(font_size)
                    r.font.color.rgb = RGBColor(0, 0, 0)
                    if r_idx < header_rows:
                        r.bold = True

    return nested
