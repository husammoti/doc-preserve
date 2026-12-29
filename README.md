# DocPreserve

A local, privacy-first Python tool that converts document photos and scans into editable, structured Microsoft Word (`.docx`) files.

It runs **100% locally on CPU** (no GPU, CUDA, cloud APIs, or API keys required) and puts a **zero-data structural privacy barrier** between OCR extraction and layout verification.

---

## How It Works

```text
[ Document Photo / Scan (PNG / JPG) ]
                 │
                 ▼
┌────────────────────────────────────────┐
│  STAGE 1: Local OCR & Grid Extraction  │  OpenCV morphological line detection
│  (OpenCV + Tesseract OCR)              │  + pytesseract spatial cell mapping
└────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────┐
│  PRIVACY BARRIER: Skeletonizer         │  Strips 100% of text, names, and numbers.
│  (doc_preserve/skeletonizer.py)        │  Emits only block types, counts, & shapes.
└────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────┐
│  STAGE 2: Structural Verification      │  Optional local Ollama LLM
│  (Local Ollama or Rule Linter)         │  or built-in deterministic rule linter.
└────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────┐
│  STAGE 3: Patcher & .docx Compiler     │  Balances ragged table rows, fixes heading
│  (python-docx)                         │  jumps, and writes native Word tables.
└────────────────────────────────────────┘
                 │
                 ▼
         [ restored.docx ]
```

### Key Features

- **Zero-data privacy barrier:** The verifier never receives document text, names, or numbers. It only inspects an anonymous wireframe (for example: `{"type": "table", "row_count": 3, "cols_per_row": [3, 3, 2]}`).
- **CPU-only footprint:** Built on `opencv-python-headless`, `numpy`, `pytesseract`, `python-docx`, `pillow` (listed explicitly as a transitive dependency via `pytesseract`), and `requests`. No heavy deep-learning runtime or GPU is needed.
- **Deterministic fallback:** Works offline with zero LLM setup; if a local [Ollama](https://ollama.com) server is reachable, it can optionally verify structure using your chosen model (default: `qwen2.5-coder:14b`).
- **Auto-patching:** Detects and repairs unbalanced table column counts, skipped heading levels (e.g., `H1` → `H3`), and empty orphan blocks.
- **Native Word output:** Generates real `.docx` paragraphs, headings, styled table grids with header shading, and an embedded reference image of the original scan.
- **Reusable A4 layout helpers:** `doc_preserve/perfect_builder_core.py` provides OpenXML utilities (`tblLayout=fixed`, explicit `tblGrid`/`tcW`/`trHeight`, crisp 0.5pt borders, nested tables, and right-tab headers) for custom A4 form or exam paper builders.

---

## Quickstart

### 1. Install the Tesseract OCR system binary

- **Debian / Ubuntu:** `sudo apt install tesseract-ocr`
- **macOS (Homebrew):** `brew install tesseract`
- **Windows:** Install from the [UB-Mannheim Tesseract releases](https://github.com/UB-Mannheim/tesseract/wiki) and add it to `PATH`.

### 2. Install Python dependencies

```bash
git clone https://github.com/husammoti/doc-preserve.git
cd doc-preserve
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Or install in editable mode (also registers the `doc-preserve` CLI command):

```bash
pip install -e ".[dev]"
```

---

## CLI Usage

Reconstruct a document image into an editable Word file:

```bash
python3 cli.py --image path/to/scan.png --output output/restored.docx
```

Inspect the exact anonymous skeleton passed to the verifier (confirming zero text is exposed):

```bash
python3 cli.py --image path/to/scan.png --output output/restored.docx --export-skeleton output/skeleton.json
```

Use a custom local Ollama model/host (falls back automatically to the built-in deterministic rule linter if Ollama is unreachable):

```bash
python3 cli.py \
  --image path/to/scan.png \
  --output output/restored.docx \
  --model qwen2.5-coder:14b \
  --host http://localhost:11434
```

Show all CLI options:

```bash
python3 cli.py --help
```

---

## Project Layout

```text
doc-preserve/
├── cli.py                             # Command-line entry point
├── doc_preserve/
│   ├── __init__.py                    # Public package exports
│   ├── models.py                      # DocumentModel & block dataclasses
│   ├── skeletonizer.py                # Zero-data structural skeleton extractor
│   ├── pipeline.py                    # End-to-end HybridDocPreserver orchestrator
│   ├── perfect_builder_core.py        # Fixed-layout A4 OpenXML Word helpers
│   └── engines/
│       ├── __init__.py
│       ├── ocr_engine.py              # OpenCV grid detector + Tesseract OCR engine
│       ├── verifier.py                # Local Ollama / deterministic rule verifier
│       ├── patcher.py                 # Structural patch applier
│       └── docx_builder.py            # Native python-docx compiler
├── tests/
│   └── test_pipeline.py               # Privacy, patching, and .docx unit tests
├── pyproject.toml
├── requirements.txt
├── LICENSE                            # MIT License
└── README.md
```

---

## Testing

Run the automated test suite (uses synthetic data only and does not require Tesseract or OpenCV):

```bash
pytest tests/test_pipeline.py -v
```

The tests verify:
1. Zero-data leakage through `StructuralSkeletonizer`.
2. Automatic balancing of ragged tables via `StructuralVerifier` + `DocumentPatcher`.
3. Valid `.docx` compilation with native Word tables via `DocxBuilder`.

---

## Limitations

- **Single-image input:** The current CLI processes one image (`PNG`/`JPG`) per run. Multi-page PDF rendering, archival PDF layering, and alternate engines such as Docling, RapidOCR, or PyMuPDF are not bundled in this core release.
- **Printed bordered tables:** OpenCV morphological grid projection works best on straight, cleanly lit scans with visible table borders. Borderless tables, heavy perspective skew, or dense handwriting may require preprocessing or manual adjustment.
- **Heuristic heading detection:** Heading levels in `TesseractOCREngine` are inferred from line height and common keywords (such as `TITLE:` or `SECTION `).
- **Local LLM optional:** When Ollama is unreachable or returns invalid JSON, verification silently falls back to the deterministic rule linter.

---

## License

MIT License — see [LICENSE](LICENSE).
