"""
English Handwritten OCR using Google Gemini
============================================
Uses the Gemini vision API to extract English handwritten (and printed)
text from images and scanned PDFs.  No local GPU or heavy models required —
everything runs through the Gemini API.

Supported input formats:
    PDF  : .pdf  — all pages processed
    Image: .png, .jpg, .jpeg, .bmp, .tiff, .webp — single image

API key — supply in one of two ways (first found wins):
    1. CLI flag : --api-key  YOUR_KEY
    2. Env var  : GEMINI_API_KEY=YOUR_KEY  (or in a .env file)

Usage:
    python english_ocr_gemini.py <path_to_pdf_or_image>

    Optional flags:
        --api-key  <key>     Gemini API key
        --dpi      300       DPI for PDF-to-image conversion (default: 300)
        --output   <path>    Custom output .txt path (default: same dir as input)
        --model    <name>    Gemini model name (default: gemini-2.5-flash)
        --prompt   <text>    Override the OCR prompt sent to Gemini

Examples:
    python english_ocr_gemini.py scan.jpg --api-key YOUR_GEMINI_KEY
    python english_ocr_gemini.py scan.pdf --dpi 400
    python english_ocr_gemini.py "C:/Users/User/Downloads/hq720.jpg"

    # Or use the persistent client (server must NOT be running — this is standalone):
    python english_ocr_gemini.py image.jpg

Required packages (already installed):
    pip install google-generativeai pymupdf pillow python-dotenv
"""

import argparse
import io
import os
import sys
import time
from pathlib import Path

import fitz  # pymupdf
from PIL import Image

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass  # python-dotenv is optional

try:
    import google.generativeai as genai
except ImportError:
    print(
        "[ERROR] google-generativeai is not installed.\n"
        "        Run:  pip install google-generativeai",
        file=sys.stderr,
    )
    sys.exit(1)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "gemini-2.5-flash"

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"}

DEFAULT_PROMPT = (
    "You are an expert OCR assistant specialising in English handwriting. "
    "Extract ALL text visible in this image exactly as written. "
    "Output only the raw extracted text — no explanations, no markdown, no extra "
    "formatting. Preserve line breaks as they appear in the original. "
    "If the page is blank or contains no readable text, output only the single word: BLANK"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def pil_to_bytes(image: Image.Image, fmt: str = "PNG") -> bytes:
    """Convert a PIL image to raw bytes."""
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


def pdf_page_to_pil(pdf_path: str, page_index: int, dpi: int) -> Image.Image:
    """Rasterise one PDF page to a PIL RGB image."""
    doc = fitz.open(pdf_path)
    page = doc[page_index]
    zoom = dpi / 72
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    doc.close()
    return img


def call_gemini(
    image: Image.Image,
    model,
    prompt: str,
    retries: int = 3,
    retry_delay: float = 5.0,
) -> str:
    """
    Send one image to Gemini and return the extracted text.
    Retries on transient API errors.
    """
    img_bytes = pil_to_bytes(image, fmt="PNG")
    image_part = {"mime_type": "image/png", "data": img_bytes}

    for attempt in range(1, retries + 1):
        try:
            response = model.generate_content([prompt, image_part])
            text = response.text.strip()
            return "" if text.upper() == "BLANK" else text
        except Exception as exc:
            if attempt == retries:
                print(f"\n[WARN] Gemini API error after {retries} attempts: {exc}")
                return ""
            print(f"\n[WARN] Gemini API error (attempt {attempt}/{retries}): {exc}")
            print(f"       Retrying in {retry_delay}s...")
            time.sleep(retry_delay)
    return ""


# ---------------------------------------------------------------------------
# Main processing functions
# ---------------------------------------------------------------------------

def process_image(
    image_path: str,
    output_path: str,
    model,
    prompt: str,
) -> None:
    print(f"[INFO] Image : {image_path}")
    print(f"[INFO] Output: {output_path}\n")
    print("=" * 60)

    image = Image.open(image_path).convert("RGB")
    print(f"[Image] {image.width}x{image.height}px — calling Gemini...", end=" ", flush=True)

    t0 = time.time()
    text = call_gemini(image, model, prompt)
    elapsed = time.time() - t0

    line_count = len([l for l in text.splitlines() if l.strip()])
    print(f"done ({elapsed:.1f}s) — {line_count} line(s) detected\n")

    print("--- Extracted text ---")
    print(text if text.strip() else "[No text detected]")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"Source : {image_path}\n")
        f.write(f"Model  : {model.model_name}\n")
        f.write(f"Lines  : {line_count}\n")
        f.write("=" * 60 + "\n\n")
        f.write(text)

    print("\n" + "=" * 60)
    print(f"[DONE] Text saved to: {output_path}")


def process_pdf(
    pdf_path: str,
    output_path: str,
    dpi: int,
    model,
    prompt: str,
) -> None:
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    doc.close()

    print(f"[INFO] PDF   : {pdf_path}")
    print(f"[INFO] Pages : {total_pages}")
    print(f"[INFO] DPI   : {dpi}")
    print(f"[INFO] Model : {model.model_name}")
    print(f"[INFO] Output: {output_path}\n")
    print("=" * 60)

    all_results = []

    for page_idx in range(total_pages):
        page_num = page_idx + 1
        print(f"[Page {page_num}/{total_pages}] Rasterising...", end=" ", flush=True)

        image = pdf_page_to_pil(pdf_path, page_idx, dpi)
        print(f"{image.width}x{image.height}px — calling Gemini...", end=" ", flush=True)

        t0 = time.time()
        text = call_gemini(image, model, prompt)
        elapsed = time.time() - t0

        line_count = len([l for l in text.splitlines() if l.strip()])
        print(f"done ({elapsed:.1f}s) — {line_count} line(s)")
        preview = text[:120] if text.strip() else "[No text detected]"
        print(f"  {preview}\n")

        all_results.append(f"--- Page {page_num} ---\n{text}\n")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"Source : {pdf_path}\n")
        f.write(f"Model  : {model.model_name}\n")
        f.write(f"Pages  : {total_pages}\n")
        f.write("=" * 60 + "\n\n")
        f.write("\n".join(all_results))

    print("=" * 60)
    print(f"[DONE] Text saved to: {output_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="English handwritten OCR via Google Gemini — supports PDFs and images."
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to image or PDF. Wrap paths with spaces in double quotes.",
    )
    parser.add_argument(
        "--api-key", type=str, default=None,
        help="Gemini API key. Overrides GEMINI_API_KEY environment variable.",
    )
    parser.add_argument(
        "--dpi", type=int, default=300,
        help="DPI for PDF rasterisation (default: 300).",
    )
    parser.add_argument(
        "--output", type=str, default=None,
        help="Output .txt file path (default: same directory as input).",
    )
    parser.add_argument(
        "--model", type=str, default=DEFAULT_MODEL,
        help=f"Gemini model name (default: {DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--prompt", type=str, default=DEFAULT_PROMPT,
        help="OCR prompt sent to Gemini (advanced — usually leave as default).",
    )

    args = parser.parse_args()

    # --- Resolve API key ---
    api_key = args.api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key.strip() == "your_api_key_here":
        print(
            "[ERROR] Gemini API key not set.\n"
            "        Create a .env file in the project folder with:\n"
            "            GEMINI_API_KEY=your_actual_key\n"
            "        Or pass it directly:  --api-key YOUR_KEY\n"
            "        Get a free key at: https://aistudio.google.com/app/apikey",
            file=sys.stderr,
        )
        sys.exit(1)

    # --- Resolve input path ---
    input_path = Path(args.input).resolve()
    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    suffix = input_path.suffix.lower()
    if suffix != ".pdf" and suffix not in IMAGE_EXTENSIONS:
        print(f"[ERROR] Unsupported file type: {suffix}", file=sys.stderr)
        print(f"        Supported: .pdf, {', '.join(sorted(IMAGE_EXTENSIONS))}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output).resolve() if args.output else input_path.with_suffix(".txt")

    # --- Initialise Gemini ---
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name=args.model)
    print(f"[INFO] Gemini model : {args.model}")

    # --- Run OCR ---
    if suffix == ".pdf":
        process_pdf(str(input_path), str(output_path), args.dpi, model, args.prompt)
    else:
        process_image(str(input_path), str(output_path), model, args.prompt)


if __name__ == "__main__":
    main()
