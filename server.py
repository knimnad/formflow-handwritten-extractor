"""
English OCR — Persistent GPU Server
=====================================
Loads TrOCR + CRAFT once into GPU memory and stays running.
Send images via the client or directly via HTTP POST.

Start server:
    python server.py
    python server.py --small          # use base model (faster)
    python server.py --port 5050      # custom port (default: 5000)

Then use the client:
    python ocr_client.py image.jpg
    python ocr_client.py scan.pdf
"""

import argparse
import sys
import time
import traceback
from pathlib import Path

from flask import Flask, jsonify, request

# ── Import OCR helpers straight from english_ocr.py ──────────────────────────
sys.path.insert(0, str(Path(__file__).parent))
from english_ocr import (
    CRAFT_AVAILABLE,
    DEVICE,
    IMAGE_EXTENSIONS,
    MODEL_BASE,
    MODEL_LARGE,
    load_craft,
    load_trocr,
    ocr_image,
    pdf_page_to_pil,
)

import fitz
from PIL import Image

# ─────────────────────────────────────────────────────────────────────────────

app = Flask(__name__)

# Globals — set once at startup
PROCESSOR = None
MODEL = None
CRAFT = None


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/ping", methods=["GET"])
def ping():
    """Health check."""
    return jsonify({"status": "ok", "device": DEVICE, "model": MODEL.config.name_or_path})


@app.route("/ocr", methods=["POST"])
def ocr():
    """
    Body (JSON): { "path": "C:/path/to/image_or_pdf.jpg", "line_threshold": 12 }
    Returns:     { "text": "...", "lines": 5, "elapsed": 1.23 }
    """
    data = request.get_json(force=True, silent=True) or {}
    path_str = data.get("path", "").strip()
    line_threshold = int(data.get("line_threshold", 12))

    if not path_str:
        return jsonify({"error": "Missing 'path' in request body."}), 400

    input_path = Path(path_str)
    if not input_path.exists():
        return jsonify({"error": f"File not found: {input_path}"}), 404

    suffix = input_path.suffix.lower()
    if suffix != ".pdf" and suffix not in IMAGE_EXTENSIONS:
        return jsonify({"error": f"Unsupported file type: {suffix}"}), 400

    t0 = time.time()

    try:
        if suffix == ".pdf":
            doc = fitz.open(str(input_path))
            total_pages = len(doc)
            doc.close()
            all_text = []
            for i in range(total_pages):
                img = pdf_page_to_pil(str(input_path), i, dpi=300)
                text, _ = ocr_image(img, PROCESSOR, MODEL, CRAFT, line_threshold)
                all_text.append(f"--- Page {i+1} ---\n{text}")
            full_text = "\n\n".join(all_text)
            line_count = full_text.count("\n")
        else:
            image = Image.open(str(input_path)).convert("RGB")
            full_text, line_count = ocr_image(image, PROCESSOR, MODEL, CRAFT, line_threshold)

    except Exception as exc:
        traceback.print_exc()
        return jsonify({"error": str(exc)}), 500

    elapsed = round(time.time() - t0, 2)
    print(f"[OCR] {input_path.name}  →  {line_count} lines in {elapsed}s")

    # Save .txt alongside the source file
    out_path = input_path.with_suffix(".txt")
    out_path.write_text(full_text, encoding="utf-8")

    return jsonify({"text": full_text, "lines": line_count, "elapsed": elapsed, "saved": str(out_path)})


# ─────────────────────────────────────────────────────────────────────────────
# Startup
# ─────────────────────────────────────────────────────────────────────────────

def main():
    global PROCESSOR, MODEL, CRAFT

    parser = argparse.ArgumentParser(description="Persistent English OCR server.")
    parser.add_argument("--small", action="store_true", help="Use trocr-base-handwritten (faster).")
    parser.add_argument("--model", type=str, default=None, help="Custom HuggingFace model ID.")
    parser.add_argument("--port", type=int, default=5000, help="Port to listen on (default: 5000).")
    args = parser.parse_args()

    model_name = args.model or (MODEL_BASE if args.small else MODEL_LARGE)

    print("=" * 60)
    print("  English OCR — Persistent GPU Server")
    print("=" * 60)

    PROCESSOR, MODEL = load_trocr(model_name)
    CRAFT = load_craft()

    print(f"\n[SERVER] Model is hot in {'GPU' if DEVICE == 'cuda' else 'CPU'} memory.")
    print(f"[SERVER] Listening on http://127.0.0.1:{args.port}")
    print(f"[SERVER] Use:  python ocr_client.py <image_or_pdf>\n")

    app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
