"""
DocPreserve: Local Privacy-First Hybrid Document Reconstructor.
Stage 1: Deterministic OCR/Layout extraction.
Stage 2: Anonymous Structural Skeletonizer -> Verification & Patching.
Stage 3: Authentic Microsoft Word (.docx) Compilation.
"""
from .models import DocumentModel, HeadingBlock, ParagraphBlock, TableBlock, ImageBlock
from .skeletonizer import StructuralSkeletonizer
from .pipeline import HybridDocPreserver

__version__ = "1.0.0"
__all__ = [
    "DocumentModel",
    "HeadingBlock",
    "ParagraphBlock",
    "TableBlock",
    "ImageBlock",
    "StructuralSkeletonizer",
    "HybridDocPreserver",
]
