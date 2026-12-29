#!/usr/bin/env python3
"""
CLI entry point for DocPreserve.
Usage:
    python3 cli.py --image path/to/document.png --output path/to/output.docx
"""
import argparse
import os
import sys

# Ensure doc_preserve is importable when running cli.py directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(
        description="DocPreserve: Local Privacy-First Hybrid Document Reconstructor (Photo -> Word .docx)"
    )
    parser.add_argument(
        "--image", "-i",
        required=True,
        help="Path to the input document image (JPG/PNG)"
    )
    parser.add_argument(
        "--output", "-o",
        default="restored_document.docx",
        help="Target output Word (.docx) file path (default: restored_document.docx)"
    )
    parser.add_argument(
        "--export-skeleton", "-s",
        help="Optional path to save the anonymous structural skeleton JSON"
    )
    parser.add_argument(
        "--model", "-m",
        default="qwen2.5-coder:14b",
        help="Local Ollama model name for structural verification (default: qwen2.5-coder:14b)"
    )
    parser.add_argument(
        "--host",
        default="http://localhost:11434",
        help="Ollama host URL (default: http://localhost:11434)"
    )

    args = parser.parse_args()

    # Lazy import so `--help` works without optional OCR/DOCX dependencies installed
    from doc_preserve.pipeline import HybridDocPreserver

    print("\n" + "=" * 60)
    print(" DocPreserve: Privacy-First Hybrid Document Reconstructor")
    print("=" * 60)
    print(f"[*] Input Image:    {args.image}")
    print(f"[*] Target Output:  {args.output}")
    print(f"[*] Local AI Model: {args.model} ({args.host})")
    print("[*] Privacy Shield: ENABLED (0 text/PII seen by verifier - structure only)")
    print("-" * 60)

    try:
        preserver = HybridDocPreserver(
            ollama_model=args.model,
            ollama_host=args.host
        )

        report = preserver.process(
            input_image_path=args.image,
            output_docx_path=args.output,
            export_skeleton_path=args.export_skeleton
        )

        print("\n[+] SUCCESS!")
        print(f"[+] Output File:     {report['output_docx']}")
        print(f"[+] Total Blocks:    {report['total_blocks']}")
        print(f"[+] Patches Applied: {report['patches_applied']}")
        if report["patches_applied"] > 0:
            for p in report["patch_details"]:
                print(f"    - Fixed: {p.get('action')} on Block #{p.get('block_id')} ({p.get('reason', '')})")
        print(f"[+] Privacy Check:   {report['privacy_guarantee']}")
        print("=" * 60 + "\n")

    except Exception as e:
        print(f"\n[!] Error during document preservation: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
