"""
OCR & Document Extraction Engines.
Integrates OpenCV morphological grid projection + Tesseract spatial OCR
to extract 2D tables, headings, and formatted paragraphs.
"""
from __future__ import annotations

import os
import re
from typing import List, Dict, Any, Tuple

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import numpy as np
except ImportError:
    np = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

from ..models import DocumentModel, HeadingBlock, ParagraphBlock, TableBlock, ImageBlock


class BaseOCREngine:
    def extract_document(self, image_path: str) -> DocumentModel:
        raise NotImplementedError


class TesseractOCREngine(BaseOCREngine):
    """
    Morphological Grid Projection + Spatial OCR Engine.
    Detects physical table grids, maps words into 2D cell matrices,
    and preserves document reading order top-to-bottom.
    """
    def is_available(self) -> bool:
        if cv2 is None or np is None or pytesseract is None:
            return False
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def extract_document(self, image_path: str) -> DocumentModel:
        if not self.is_available():
            raise RuntimeError(
                "TesseractOCREngine requires opencv-python-headless, numpy, pytesseract, "
                "and the system tesseract-ocr binary."
            )

        img_bgr = cv2.imread(image_path)
        if img_bgr is None:
            raise ValueError(f"Could not read image: {image_path}")

        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

        # Step 1: Detect and extract true data tables (excluding full-page outer frames)
        tables_data, table_boxes = self._detect_and_extract_tables(gray)

        # Step 2: Mask out table areas so non-table OCR does not duplicate them
        non_table_gray = gray.copy()
        for (tx, ty, tw, th) in table_boxes:
            cv2.rectangle(non_table_gray, (tx, ty), (tx + tw, ty + th), 255, -1)

        # Step 3: Extract structured text blocks from non-table regions
        text_blocks = self._extract_text_blocks(non_table_gray)

        # Step 4: Interleave text blocks and tables in physical vertical order
        all_elements: List[Tuple[int, Any]] = []

        for tb in text_blocks:
            all_elements.append((tb["y"], tb["block"]))

        for t_info in tables_data:
            if t_info["table_block"].rows:
                all_elements.append((t_info["y"], t_info["table_block"]))

        # Sort strictly by vertical coordinate
        all_elements.sort(key=lambda item: item[0])

        doc = DocumentModel(title=os.path.basename(image_path))
        for _, block in all_elements:
            doc.add_block(block)

        # Attach original image as visual proof reference
        doc.add_block(ImageBlock(
            id=0,
            type="image",
            image_path=image_path,
            width_inches=5.8,
            caption="Visual Reference (Original Preserved Scan)"
        ))

        return doc

    def _detect_and_extract_tables(self, gray: np.ndarray) -> Tuple[List[Dict[str, Any]], List[Tuple[int, int, int, int]]]:
        thresh = cv2.adaptiveThreshold(~gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -2)

        scale = 30
        h_size = max(10, int(gray.shape[1] / scale))
        h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (h_size, 1))
        h_lines = cv2.dilate(cv2.erode(thresh, h_kernel), h_kernel)

        v_size = max(10, int(gray.shape[0] / scale))
        v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, v_size))
        v_lines = cv2.dilate(cv2.erode(thresh, v_kernel), v_kernel)

        table_grid = h_lines + v_lines
        contours, _ = cv2.findContours(table_grid, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

        page_area = gray.shape[0] * gray.shape[1]
        candidates = []

        for tc in contours:
            tx, ty, tw, th = cv2.boundingRect(tc)
            area_ratio = (tw * th) / page_area

            # Only select true data tables: exclude full-page container frames (> 0.28) and tiny noise (< 0.012)
            if 0.012 < area_ratio < 0.28 and tw > 160 and th > 45:
                candidates.append((tx, ty, tw, th))

        # Sort largest-first and skip boxes fully contained inside an already-accepted box
        candidates.sort(key=lambda b: b[2] * b[3], reverse=True)
        tables_data = []
        table_boxes = []

        for (tx, ty, tw, th) in candidates:
            if any(
                tx >= ax and ty >= ay and tx + tw <= ax + aw and ty + th <= ay + ah
                for (ax, ay, aw, ah) in table_boxes
            ):
                continue
            table_boxes.append((tx, ty, tw, th))
            matrix = self._extract_table_matrix(gray[ty:ty+th, tx:tx+tw])
            if matrix and len(matrix) >= 2 and max(len(r) for r in matrix) >= 2:
                max_cols = max(len(r) for r in matrix)
                norm_matrix = [r + [""] * (max_cols - len(r)) for r in matrix]
                tb = TableBlock(
                    id=0,
                    type="table",
                    rows=norm_matrix,
                    has_header=True,
                    col_count=max_cols
                )
                tables_data.append({"y": ty, "table_block": tb})

        return tables_data, table_boxes

    def _extract_table_matrix(self, table_crop: np.ndarray) -> List[List[str]]:
        th, tw = table_crop.shape
        thresh = cv2.adaptiveThreshold(~table_crop, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -2)

        # Horizontal row separators
        h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
        h_lines = cv2.dilate(cv2.erode(thresh, h_kernel), h_kernel)
        h_proj = np.sum(h_lines, axis=1)

        y_cuts = [0]
        for y in range(len(h_proj)):
            if h_proj[y] > 0 and (not y_cuts or y - y_cuts[-1] > 16):
                y_cuts.append(y)
        if y_cuts[-1] < th - 10:
            y_cuts.append(th)

        # Vertical column separators
        v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 15))
        v_lines = cv2.dilate(cv2.erode(thresh, v_kernel), v_kernel)
        v_proj = np.sum(v_lines, axis=0)

        x_cuts = [0]
        for x in range(len(v_proj)):
            if v_proj[x] > 0 and (not x_cuts or x - x_cuts[-1] > 30):
                x_cuts.append(x)
        if x_cuts[-1] < tw - 15:
            x_cuts.append(tw)

        if len(y_cuts) < 2 or len(x_cuts) < 2:
            return []

        # Single-pass OCR on table crop
        data = pytesseract.image_to_data(table_crop, output_type=pytesseract.Output.DICT)
        matrix = [['' for _ in range(len(x_cuts) - 1)] for _ in range(len(y_cuts) - 1)]

        for i in range(len(data['text'])):
            w = data['text'][i].strip()
            if not w or w in ['|', '_', '~']:
                continue
            cx = data['left'][i] + data['width'][i] / 2
            cy = data['top'][i] + data['height'][i] / 2

            r_idx = -1
            for r in range(len(y_cuts) - 1):
                if y_cuts[r] <= cy < y_cuts[r + 1]:
                    r_idx = r
                    break

            c_idx = -1
            for c in range(len(x_cuts) - 1):
                if x_cuts[c] <= cx < x_cuts[c + 1]:
                    c_idx = c
                    break

            if r_idx != -1 and c_idx != -1:
                clean_w = re.sub(r"[|_~]", "", w).strip()
                if clean_w:
                    if matrix[r_idx][c_idx]:
                        matrix[r_idx][c_idx] += ' ' + clean_w
                    else:
                        matrix[r_idx][c_idx] = clean_w

        # Filter out empty rows
        non_empty_rows = [r for r in matrix if any(c for c in r)]
        return non_empty_rows

    def _extract_text_blocks(self, non_table_gray: np.ndarray) -> List[Dict[str, Any]]:
        data = pytesseract.image_to_data(non_table_gray, output_type=pytesseract.Output.DICT)
        n_boxes = len(data['text'])

        lines: List[Dict[str, Any]] = []
        current_line_words = []
        current_top = -1
        current_left = -1
        current_height = -1

        for i in range(n_boxes):
            word = data['text'][i].strip()
            if not word or word in ['|', '_']:
                continue

            top = data['top'][i]
            left = data['left'][i]
            height = data['height'][i]

            if current_top == -1 or abs(top - current_top) < 12:
                current_line_words.append(word)
                current_top = top if current_top == -1 else min(current_top, top)
                current_left = left if current_left == -1 else min(current_left, left)
                current_height = max(current_height, height)
            else:
                line_str = " ".join(current_line_words).strip()
                if line_str:
                    lines.append({"y": current_top, "x": current_left, "h": current_height, "text": line_str})
                current_line_words = [word]
                current_top = top
                current_left = left
                current_height = height

        if current_line_words:
            line_str = " ".join(current_line_words).strip()
            if line_str:
                lines.append({"y": current_top, "x": current_left, "h": current_height, "text": line_str})

        # Classify lines into Headings, List/Question items, or Paragraphs
        classified_blocks: List[Dict[str, Any]] = []
        for l in lines:
            txt = l["text"].strip()
            y = l["y"]
            h = l["h"]

            # Document headers / titles
            if h >= 22 or any(k in txt.upper() for k in ["QUESTION PAPER", "EXAMINATION:", "TITLE:"]):
                classified_blocks.append({
                    "y": y,
                    "block": HeadingBlock(id=0, type="heading", text=txt, level=1, alignment="center")
                })
            elif any(k in txt.upper() for k in ["SUBJECT:", "MAX. MARKS:", "INSTRUCTIONS TO CANDIDATE", "SECTION "]):
                classified_blocks.append({
                    "y": y,
                    "block": HeadingBlock(id=0, type="heading", text=txt, level=2, alignment="left")
                })
            else:
                is_item_lead = bool(re.match(r"^(Q\s*\d+|[a-e]\)|\d+\.)", txt, re.IGNORECASE))
                classified_blocks.append({
                    "y": y,
                    "block": ParagraphBlock(id=0, type="paragraph", text=txt, is_bold=is_item_lead)
                })

        return classified_blocks


class EngineFactory:
    @staticmethod
    def get_best_engine() -> BaseOCREngine:
        tesseract = TesseractOCREngine()
        if tesseract.is_available():
            return tesseract
        raise RuntimeError(
            "No OCR engine available. Install opencv-python-headless, numpy, pytesseract, "
            "and the system tesseract-ocr binary."
        )
