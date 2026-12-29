"""
Data models representing document blocks, tables, and structural skeletons.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class Block:
    id: int
    type: str  # 'heading', 'paragraph', 'table', 'image', 'separator'
    alignment: str = "left"  # 'left', 'center', 'right', 'justify'


@dataclass
class HeadingBlock(Block):
    text: str = ""
    level: int = 1  # 1 to 6
    is_bold: bool = True


@dataclass
class ParagraphBlock(Block):
    text: str = ""
    is_bold: bool = False
    is_italic: bool = False
    line_count: int = 1


@dataclass
class TableBlock(Block):
    rows: List[List[str]] = field(default_factory=list)
    has_header: bool = True
    col_count: int = 0


@dataclass
class ImageBlock(Block):
    image_bytes: Optional[bytes] = None
    image_path: Optional[str] = None
    width_inches: float = 3.0
    caption: str = ""


@dataclass
class DocumentModel:
    title: str = "Preserved Document"
    blocks: List[Block] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_block(self, block: Block):
        block.id = len(self.blocks)
        self.blocks.append(block)
