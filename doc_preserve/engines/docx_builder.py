"""
Word Document (.docx) Builder.
Compiles a patched DocumentModel into an authentic Microsoft Word (.docx) file
with true visible table gridlines, shaded headers, proper margins, and hierarchical headings.
"""
import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

from ..models import DocumentModel, HeadingBlock, ParagraphBlock, TableBlock, ImageBlock


class DocxBuilder:
    def __init__(self, font_name: str = "Calibri"):
        self.font_name = font_name

    def build_docx(self, doc_model: DocumentModel, output_path: str) -> str:
        doc = Document()

        # Set 1-inch margins
        for section in doc.sections:
            section.top_margin = Inches(1.0)
            section.bottom_margin = Inches(1.0)
            section.left_margin = Inches(1.0)
            section.right_margin = Inches(1.0)

        # Render each block
        for block in doc_model.blocks:
            if isinstance(block, HeadingBlock):
                self._render_heading(doc, block)
            elif isinstance(block, ParagraphBlock):
                self._render_paragraph(doc, block)
            elif isinstance(block, TableBlock):
                self._render_table(doc, block)
            elif isinstance(block, ImageBlock):
                self._render_image(doc, block)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        doc.save(output_path)
        return output_path

    def _render_heading(self, doc: Document, block: HeadingBlock):
        p = doc.add_paragraph()
        run = p.add_run(block.text)
        run.bold = True
        run.font.name = self.font_name

        sizes = {1: 15, 2: 13, 3: 11.5, 4: 11}
        run.font.size = Pt(sizes.get(block.level, 12))
        run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)  # Deep slate

        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)

        if block.alignment == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif block.alignment == "right":
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    def _render_paragraph(self, doc: Document, block: ParagraphBlock):
        p = doc.add_paragraph()
        run = p.add_run(block.text)
        run.font.name = self.font_name
        run.font.size = Pt(10.5)
        run.bold = block.is_bold
        run.italic = block.is_italic

        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15

        if block.alignment == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif block.alignment == "right":
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif block.alignment == "justify":
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def _render_table(self, doc: Document, block: TableBlock):
        if not block.rows:
            return

        row_count = len(block.rows)
        col_count = max(len(r) for r in block.rows)
        if col_count == 0 or row_count == 0:
            return

        # Add native table with visible Table Grid borders
        table = doc.add_table(rows=row_count, cols=col_count)
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True

        for r_idx, row in enumerate(block.rows):
            for c_idx in range(col_count):
                cell_value = row[c_idx] if c_idx < len(row) else ""
                cell = table.cell(r_idx, c_idx)
                cell.text = str(cell_value).strip()
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

                # Set cell padding (top/bottom/left/right)
                tcPr = cell._tc.get_or_add_tcPr()
                tcMar = OxmlElement('w:tcMar')
                for m in ['top', 'bottom']:
                    node = OxmlElement(f'w:{m}')
                    node.set(qn('w:w'), '120')  # 6pt
                    node.set(qn('w:type'), 'dxa')
                    tcMar.append(node)
                for m in ['left', 'right']:
                    node = OxmlElement(f'w:{m}')
                    node.set(qn('w:w'), '160')  # 8pt
                    node.set(qn('w:type'), 'dxa')
                    tcMar.append(node)
                tcPr.append(tcMar)

                # Format text runs inside the cell
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    for r in p.runs:
                        r.font.name = self.font_name
                        r.font.size = Pt(9.5)
                        if r_idx == 0 and block.has_header:
                            r.bold = True
                            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

                # Shading for header row
                if r_idx == 0 and block.has_header:
                    shading = parse_xml(r'<w:shd {} w:fill="E2E8F0"/>'.format(nsdecls('w')))
                    cell._tc.get_or_add_tcPr().append(shading)

        # Spacing after table
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    def _render_image(self, doc: Document, block: ImageBlock):
        if block.image_path and os.path.exists(block.image_path):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(block.image_path, width=Inches(block.width_inches))
            if block.caption:
                caption_p = doc.add_paragraph()
                caption_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                c_run = caption_p.add_run(block.caption)
                c_run.font.size = Pt(9)
                c_run.italic = True
