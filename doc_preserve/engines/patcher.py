"""
Document Patcher Engine.
Applies structural fixes to the actual DocumentModel based on verified patch instructions.
"""
from typing import List, Dict, Any
from ..models import DocumentModel, TableBlock, HeadingBlock


class DocumentPatcher:
    """
    Applies layout and structural patches to a DocumentModel.
    """

    @staticmethod
    def apply_patches(doc: DocumentModel, patches: List[Dict[str, Any]]) -> DocumentModel:
        if not isinstance(patches, list) or not patches:
            return doc

        # Map blocks by id
        block_map = {b.id: b for b in doc.blocks}
        blocks_to_remove = set()

        for patch in patches:
            if not isinstance(patch, dict):
                continue

            action = patch.get("action")
            block_id = patch.get("block_id")

            if not isinstance(block_id, int) or isinstance(block_id, bool) or block_id not in block_map:
                continue

            block = block_map[block_id]

            # Patch 1: Balance Table Rows
            if action == "balance_table" and isinstance(block, TableBlock):
                target_cols = patch.get("target_cols", block.col_count)
                if not isinstance(target_cols, int) or isinstance(target_cols, bool) or not (1 <= target_cols <= 50):
                    continue
                new_rows = []
                for row in block.rows:
                    padded_row = list(row)
                    while len(padded_row) < target_cols:
                        padded_row.append("")  # Pad empty cell
                    new_rows.append(padded_row)
                block.rows = new_rows
                block.col_count = target_cols

            # Patch 2: Normalize Heading Level
            elif action == "normalize_heading" and isinstance(block, HeadingBlock):
                new_lvl = patch.get("new_level", 1)
                if not isinstance(new_lvl, int) or isinstance(new_lvl, bool) or not (1 <= new_lvl <= 6):
                    continue
                block.level = new_lvl

            # Patch 3: Remove Empty Block
            elif action == "remove_empty_block":
                blocks_to_remove.add(block_id)

        # Rebuild block list without removed blocks and re-index
        new_blocks = [b for b in doc.blocks if b.id not in blocks_to_remove]
        for idx, b in enumerate(new_blocks):
            b.id = idx
        doc.blocks = new_blocks

        return doc
