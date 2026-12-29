"""
Automated tests for DocPreserve.
Verifies:
1. Zero-Data Privacy Guarantee (sensitive text is 100% stripped from skeleton).
2. Auto-patching of unbalanced tables and defensive handling of malformed patches.
3. Authentic .docx compilation.
"""
import json
import os
import sys
from docx import Document

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from doc_preserve.models import DocumentModel, HeadingBlock, ParagraphBlock, TableBlock
from doc_preserve.skeletonizer import StructuralSkeletonizer
from doc_preserve.engines.verifier import StructuralVerifier
from doc_preserve.engines.patcher import DocumentPatcher
from doc_preserve.engines.docx_builder import DocxBuilder


def test_privacy_skeletonizer_zero_data_leakage():
    """
    Ensures zero words, names, SSNs, or salary figures leak into the structural skeleton.
    """
    sensitive_name = "Jane Alexander Doe"
    sensitive_ssn = "987-65-4321"
    sensitive_salary = "$185,500.00"

    doc = DocumentModel(title="Confidential Executive Contract")
    doc.add_block(HeadingBlock(id=0, type="heading", text=f"Employment Agreement for {sensitive_name}", level=1))
    doc.add_block(ParagraphBlock(id=1, type="paragraph", text=f"Taxpayer identification number: {sensitive_ssn}."))
    doc.add_block(TableBlock(
        id=2,
        type="table",
        rows=[
            ["Compensation Component", "Annual Value"],
            ["Base Salary", sensitive_salary]
        ]
    ))

    # Extract structural skeleton
    skeleton = StructuralSkeletonizer.extract_skeleton(doc)
    skeleton_str = json.dumps(skeleton)

    # STRICT ASSERTIONS: Not a single private identifier must exist in the skeleton
    assert sensitive_name not in skeleton_str
    assert sensitive_ssn not in skeleton_str
    assert sensitive_salary not in skeleton_str
    assert "Employment" not in skeleton_str
    assert "Taxpayer" not in skeleton_str
    assert "Base Salary" not in skeleton_str

    # Only counts and structural flags must be present
    assert skeleton["document_summary"]["total_blocks"] == 3
    assert skeleton["structural_skeleton"][2]["row_count"] == 2
    assert skeleton["structural_skeleton"][2]["cols_per_row"] == [2, 2]


def test_structural_auto_patching():
    """
    Verifies that the verifier flags an unbalanced table (3 cols header, 2 cols row 2)
    and the patcher automatically pads it to 3 columns.
    """
    doc = DocumentModel(title="Unbalanced Table Document")
    doc.add_block(HeadingBlock(id=0, type="heading", text="Quarterly Review", level=1))
    # Unbalanced table: row 0 has 3 cols, row 1 has only 2 cols
    doc.add_block(TableBlock(
        id=1,
        type="table",
        rows=[
            ["Q1", "Q2", "Q3"],
            ["100", "200"]  # Missing 3rd column
        ],
        has_header=True
    ))

    skeleton = StructuralSkeletonizer.extract_skeleton(doc)
    verifier = StructuralVerifier()
    patches = verifier.verify_skeleton(skeleton)

    assert len(patches) > 0
    assert patches[0]["action"] == "balance_table"
    assert patches[0]["target_cols"] == 3

    # Apply patch
    patched_doc = DocumentPatcher.apply_patches(doc, patches)
    table_block = patched_doc.blocks[1]
    assert isinstance(table_block, TableBlock)
    assert len(table_block.rows[1]) == 3
    assert table_block.rows[1][2] == ""  # Padded with blank cell


def test_docx_compilation(tmp_path):
    """
    Verifies that a valid Word (.docx) file is created with proper headers and tables.
    """
    doc = DocumentModel(title="Test Preservation Document")
    doc.add_block(HeadingBlock(id=0, type="heading", text="Preserved Document Title", level=1, alignment="center"))
    doc.add_block(ParagraphBlock(id=1, type="paragraph", text="This is a preserved paragraph explaining the records."))
    doc.add_block(TableBlock(
        id=2,
        type="table",
        rows=[
            ["Category", "Score", "Remarks"],
            ["Fidelity", "100%", "Accurate"],
            ["Structure", "100%", "Aligned"]
        ]
    ))

    output_file = str(tmp_path / "test_output.docx")
    builder = DocxBuilder()
    builder.build_docx(doc, output_file)

    assert os.path.exists(output_file)
    assert os.path.getsize(output_file) > 1000

    # Read the generated docx to confirm Word structure
    word_doc = Document(output_file)
    assert len(word_doc.paragraphs) >= 2
    assert len(word_doc.tables) == 1
    assert len(word_doc.tables[0].rows) == 3
    assert len(word_doc.tables[0].columns) == 3


def test_malformed_patches_do_not_crash():
    """
    Confirms malformed Ollama patch payloads do not crash DocumentPatcher.
    """
    doc = DocumentModel(title="Malformed Patch Target")
    doc.add_block(HeadingBlock(id=0, type="heading", text="Title", level=2))
    doc.add_block(TableBlock(id=1, type="table", rows=[["A", "B"], ["1"]], col_count=2))

    # Non-list payload
    DocumentPatcher.apply_patches(doc, {})  # type: ignore[arg-type]

    # Out-of-bounds target_cols, non-int/bool new_level, non-dict items, bool block_id
    DocumentPatcher.apply_patches(doc, [
        "bad-entry",  # type: ignore[list-item]
        {"action": "balance_table", "block_id": 1, "target_cols": 99999},
        {"action": "balance_table", "block_id": True, "target_cols": 3},
        {"action": "normalize_heading", "block_id": 0, "new_level": "1"},
        {"action": "normalize_heading", "block_id": 0, "new_level": True},
        {"action": "normalize_heading", "block_id": 0, "new_level": 9},
        {"action": "balance_table", "target_cols": 99999},
    ])

    assert doc.blocks[0].level == 2
    assert len(doc.blocks[1].rows[1]) == 1


if __name__ == "__main__":
    test_privacy_skeletonizer_zero_data_leakage()
    test_structural_auto_patching()
    test_malformed_patches_do_not_crash()
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        test_docx_compilation(Path(td))
