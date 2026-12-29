"""
Privacy-Preserving Structural Skeletonizer.
Strips all textual information, personal data, and values, retaining ONLY
the document geometry, block types, counts, and hierarchy for structural verification.
"""
from typing import Dict, Any, List
from .models import DocumentModel, HeadingBlock, ParagraphBlock, TableBlock, ImageBlock


class StructuralSkeletonizer:
    """
    Extracts an anonymous structural skeleton of a document.
    GUARANTEE: Zero words, names, numbers, or private text are present in the output.
    """

    @staticmethod
    def extract_skeleton(doc: DocumentModel) -> Dict[str, Any]:
        skeleton_blocks: List[Dict[str, Any]] = []

        for block in doc.blocks:
            base_info = {
                "id": block.id,
                "type": block.type,
                "alignment": block.alignment
            }

            if isinstance(block, HeadingBlock):
                base_info.update({
                    "level": block.level,
                    "char_count": len(block.text.strip()),
                    "word_count": len(block.text.strip().split()) if block.text.strip() else 0,
                    "is_bold": block.is_bold
                })
            elif isinstance(block, ParagraphBlock):
                words = block.text.strip().split()
                base_info.update({
                    "char_count": len(block.text.strip()),
                    "word_count": len(words),
                    "line_count": block.line_count,
                    "is_bold": block.is_bold,
                    "is_italic": block.is_italic
                })
            elif isinstance(block, TableBlock):
                row_counts = len(block.rows)
                # Count columns in each row to detect unbalanced tables
                col_counts_per_row = [len(r) for r in block.rows]
                # Average cell length (without revealing contents)
                avg_cell_chars = 0
                total_cells = sum(col_counts_per_row)
                if total_cells > 0:
                    total_chars = sum(len(c.strip()) for r in block.rows for c in r)
                    avg_cell_chars = round(total_chars / total_cells, 1)

                base_info.update({
                    "row_count": row_counts,
                    "cols_per_row": col_counts_per_row,
                    "expected_cols": max(col_counts_per_row) if col_counts_per_row else 0,
                    "has_header": block.has_header,
                    "avg_cell_chars": avg_cell_chars
                })
            elif isinstance(block, ImageBlock):
                base_info.update({
                    "width_inches": block.width_inches,
                    "has_caption": bool(block.caption.strip())
                })

            skeleton_blocks.append(base_info)

        return {
            "document_summary": {
                "total_blocks": len(doc.blocks),
                "block_types": [b.type for b in doc.blocks]
            },
            "structural_skeleton": skeleton_blocks
        }
