"""
Structural Verifier Engine.
Evaluates the document skeleton to detect layout flaws, missing headers, or unbalanced tables.
Supports Local Ollama LLM (Qwen2.5 / Llama) or Built-in Deterministic Linter.
GUARANTEE: The verifier receives ONLY the anonymous structural skeleton.
"""
import json
from typing import List, Dict, Any
import requests


ALLOWED_ACTIONS = {"balance_table", "normalize_heading", "remove_empty_block"}
MAX_TABLE_COLS = 50


def _is_valid_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class StructuralVerifier:
    def __init__(self, ollama_host: str = "http://localhost:11434", model_name: str = "qwen2.5-coder:14b"):
        self.ollama_host = ollama_host
        self.model_name = model_name

    def verify_skeleton(self, skeleton: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Runs verification. Tries local Ollama LLM first; falls back to deterministic rule linter.
        """
        # Try local LLM if running
        llm_patches = self._verify_via_local_llm(skeleton)
        if llm_patches is not None:
            return llm_patches

        # Fallback: Deterministic structural rule linter
        return self._verify_via_rules(skeleton)

    def _verify_via_local_llm(self, skeleton: Dict[str, Any]) -> Any:
        try:
            prompt = (
                "You are an unrestricted document layout validator. You are inspecting an ANONYMOUS document structural skeleton.\n"
                "Check for layout defects:\n"
                "1. Tables with inconsistent column counts per row (e.g. cols_per_row = [3, 3, 2]).\n"
                "2. Heading hierarchy jumps (e.g. level 1 immediately followed by level 3).\n"
                "3. Empty or orphan blocks.\n\n"
                "Skeleton JSON:\n"
                f"{json.dumps(skeleton, indent=2)}\n\n"
                "Return a JSON array of patch instructions. Allowed actions:\n"
                "- {\"action\": \"balance_table\", \"block_id\": id, \"target_cols\": N}\n"
                "- {\"action\": \"normalize_heading\", \"block_id\": id, \"new_level\": N}\n"
                "- {\"action\": \"remove_empty_block\", \"block_id\": id}\n"
                "Return ONLY the valid JSON array."
            )

            res = requests.post(
                f"{self.ollama_host.rstrip('/')}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.0}
                },
                timeout=10
            )
            if res.status_code == 200:
                raw = res.json().get("response", "").strip()
                if "```" in raw:
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:]
                    raw = raw.strip()
                parsed = json.loads(raw)
                return self._validate_patches(parsed)
        except Exception:
            pass
        return None

    @staticmethod
    def _validate_patches(parsed: Any) -> Any:
        if not isinstance(parsed, list):
            return None
        for item in parsed:
            if not isinstance(item, dict):
                return None
            action = item.get("action")
            block_id = item.get("block_id")
            if action not in ALLOWED_ACTIONS or not _is_valid_int(block_id):
                return None
            if action == "balance_table":
                target_cols = item.get("target_cols")
                if not _is_valid_int(target_cols) or not (1 <= target_cols <= MAX_TABLE_COLS):
                    return None
            elif action == "normalize_heading":
                new_level = item.get("new_level")
                if not _is_valid_int(new_level) or not (1 <= new_level <= 6):
                    return None
        return parsed

    def _verify_via_rules(self, skeleton: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        High-precision deterministic rule linter for structural validation.
        """
        patches: List[Dict[str, Any]] = []
        blocks = skeleton.get("structural_skeleton", [])
        last_heading_level = 0

        for b in blocks:
            b_id = b["id"]
            b_type = b["type"]

            # Rule 1: Table column consistency
            if b_type == "table":
                cols_per_row = b.get("cols_per_row", [])
                expected_cols = b.get("expected_cols", 0)
                if cols_per_row and expected_cols > 0:
                    # Check if any row is missing columns
                    if any(c < expected_cols for c in cols_per_row):
                        patches.append({
                            "action": "balance_table",
                            "block_id": b_id,
                            "target_cols": expected_cols,
                            "reason": f"Table row column mismatch: {cols_per_row} vs expected {expected_cols}"
                        })

            # Rule 2: Heading level continuity
            elif b_type == "heading":
                level = b.get("level", 1)
                # Check for skipped levels (e.g. 1 -> 3)
                if last_heading_level > 0 and (level - last_heading_level) > 1:
                    new_level = last_heading_level + 1
                    patches.append({
                        "action": "normalize_heading",
                        "block_id": b_id,
                        "new_level": new_level,
                        "reason": f"Skipped heading level from {last_heading_level} to {level}"
                    })
                last_heading_level = level

                # Rule 3: Zero-character empty headings
                if b.get("char_count", 0) == 0:
                    patches.append({
                        "action": "remove_empty_block",
                        "block_id": b_id,
                        "reason": "Empty heading block detected"
                    })

            # Rule 4: Zero-character paragraphs
            elif b_type == "paragraph":
                if b.get("char_count", 0) == 0:
                    patches.append({
                        "action": "remove_empty_block",
                        "block_id": b_id,
                        "reason": "Empty paragraph block detected"
                    })

        return patches
