"""
English Handwritten OCR — TrOCR + CRAFT
========================================
Two-stage pipeline for handwriting recognition:

  Stage 1 — Text Detection (CRAFT)
      CRAFT finds every word bounding box in the image.
      Word boxes are then grouped into reading-order lines.

  Stage 2 — Recognition (TrOCR)
      Each line crop is fed into Microsoft's TrOCR
      (microsoft/trocr-large-handwritten) which outputs plain English text.

Supported input:
    PDF  : .pdf  — all pages processed
    Image: .png, .jpg, .jpeg, .bmp, .tiff, .webp

Usage:
    python english_ocr.py <path_to_pdf_or_image>

    Optional flags:
        --dpi     300          DPI for PDF rasterization (default: 300)
        --output  <path>       Custom .txt output path (default: same dir as input)
        --model   <hf_id>      HuggingFace model ID (default: microsoft/trocr-large-handwritten)
        --small                Use trocr-base-handwritten (faster, less accurate)
        --line-threshold  12   Max pixel gap to merge word boxes into one line

Examples:
    python english_ocr.py scan.jpg
    python english_ocr.py scan.pdf --dpi 400
    python english_ocr.py scan.jpg --small

Required packages:
    pip install torch torchvision transformers craft-text-detector pymupdf pillow opencv-python
    (PyTorch with CUDA: pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128)

Models are downloaded from HuggingFace on first run (~1.3 GB for large, ~340 MB for base).
"""

import argparse
import sys
import time
from pathlib import Path

import cv2
import fitz  # pymupdf
import numpy as np
import torch
from PIL import Image

try:
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
except ImportError:
    print("[ERROR] transformers not installed.\n        Run: pip install transformers", file=sys.stderr)
    sys.exit(1)

try:
    from craft_text_detector import Craft
    CRAFT_AVAILABLE = True
except ImportError:
    CRAFT_AVAILABLE = False
    print("[WARN] craft-text-detector not found — falling back to OpenCV line segmentation.")
    print("       Install for better accuracy: pip install craft-text-detector\n")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MODEL_LARGE = "microsoft/trocr-large-handwritten"
MODEL_BASE  = "microsoft/trocr-base-handwritten"

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"}

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Padding added around each line crop before passing to TrOCR
LINE_PAD = 8  # pixels


# ---------------------------------------------------------------------------
# Model loading
# ---------------------------------------------------------------------------

def load_trocr(model_name: str):
    """Download (first run) and load TrOCR processor + model."""
    print(f"[INFO] Device : {DEVICE.upper()}")
    print(f"[INFO] Model  : {model_name}")
    print("[INFO] Loading TrOCR (downloads on first run — may take a few minutes)...")
    processor = TrOCRProcessor.from_pretrained(model_name)
    model = VisionEncoderDecoderModel.from_pretrained(model_name).to(DEVICE)
    model.eval()
    print("[INFO] TrOCR loaded.\n")
    return processor, model


def load_craft() -> "Craft | None":
    """Load CRAFT text detector if available."""
    if not CRAFT_AVAILABLE:
        return None
    print("[INFO] Loading CRAFT text detector...")
    craft = Craft(
        output_dir=None,
        crop_type="box",
        cuda=(DEVICE == "cuda"),
    )
    print("[INFO] CRAFT loaded.\n")
    return craft


# ---------------------------------------------------------------------------
# PDF helpers
# ---------------------------------------------------------------------------

def pdf_page_to_pil(pdf_path: str, page_index: int, dpi: int) -> Image.Image:
    doc = fitz.open(pdf_path)
    page = doc[page_index]
    zoom = dpi / 72
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    doc.close()
    return img


# ---------------------------------------------------------------------------
# Text detection
# ---------------------------------------------------------------------------

def _boxes_from_craft(craft: "Craft", image: Image.Image) -> list:
    """
    Run CRAFT on a PIL image, return list of (x1,y1,x2,y2) axis-aligned rects.
    CRAFT returns 4-corner polygons; we take the axis-aligned bounding rect.
    """
    img_np = np.array(image.convert("RGB"))
    result = craft.detect_text(img_np)
    boxes = []
    for poly in result.get("boxes", []):
        poly = np.array(poly)
        x1, y1 = int(poly[:, 0].min()), int(poly[:, 1].min())
        x2, y2 = int(poly[:, 0].max()), int(poly[:, 1].max())
        boxes.append((x1, y1, x2, y2))
    return boxes


def _boxes_from_opencv(image: Image.Image) -> list:
    """
    Fallback: horizontal projection profile to detect text lines.
    Returns (x1, y1, x2, y2) bounding rects for each line.
    """
    img_np = np.array(image.convert("RGB"))
    gray  = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Dilate horizontally to connect words into lines
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 3))
    dilated = cv2.dilate(binary, kernel, iterations=1)

    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h_img, w_img = img_np.shape[:2]

    boxes = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        if w < 20 or h < 8:
            continue
        boxes.append((x, y, x + w, y + h))

    return boxes


def detect_text_boxes(image: Image.Image, craft) -> list:
    """Return sorted (x1,y1,x2,y2) word/line boxes, top-to-bottom left-to-right."""
    if craft is not None:
        boxes = _boxes_from_craft(craft, image)
    else:
        boxes = _boxes_from_opencv(image)

    # Sort top-to-bottom, then left-to-right
    boxes.sort(key=lambda b: (b[1], b[0]))
    return boxes


# ---------------------------------------------------------------------------
# Line grouping
# ---------------------------------------------------------------------------

def group_boxes_into_lines(boxes: list, line_threshold: int = 12) -> list:
    """
    Merge word-level (x1,y1,x2,y2) boxes into reading-order lines.

    If *line_threshold* is 0 (or left at the small default of 12) the
    threshold is computed automatically as half the median box height,
    which adapts to the image resolution.

    Two boxes are on the same line if their vertical centres are within
    the threshold of the *line's* average vertical centre (not just the
    previous box).

    Returns a list of lines, each line is a list of boxes sorted left-to-right.
    """
    if not boxes:
        return []

    # Auto-compute threshold from median box height when the default is tiny
    heights = [b[3] - b[1] for b in boxes]
    median_h = sorted(heights)[len(heights) // 2] if heights else 30
    if line_threshold <= 12:
        line_threshold = max(12, int(median_h * 0.6))

    lines: list[list] = []

    for box in boxes:
        curr_cy = (box[1] + box[3]) / 2
        placed = False
        for line in lines:
            # Compare against the average vertical centre of the whole line
            line_cy = sum((b[1] + b[3]) / 2 for b in line) / len(line)
            if abs(curr_cy - line_cy) <= line_threshold:
                line.append(box)
                placed = True
                break
        if not placed:
            lines.append([box])

    # Sort lines top-to-bottom by average Y, words left-to-right by X
    lines.sort(key=lambda ln: sum((b[1] + b[3]) / 2 for b in ln) / len(ln))
    for line in lines:
        line.sort(key=lambda b: b[0])

    return lines


def line_bounding_box(line_boxes: list) -> tuple:
    """Compute the merged bounding rect for all boxes in a line."""
    x1 = min(b[0] for b in line_boxes)
    y1 = min(b[1] for b in line_boxes)
    x2 = max(b[2] for b in line_boxes)
    y2 = max(b[3] for b in line_boxes)
    return x1, y1, x2, y2


# ---------------------------------------------------------------------------
# TrOCR inference
# ---------------------------------------------------------------------------

def recognise_line(
    line_img: Image.Image,
    processor: TrOCRProcessor,
    model: VisionEncoderDecoderModel,
) -> str:
    """Run TrOCR on a single line crop and return the recognised string."""
    # TrOCR expects RGB PIL image
    pixel_values = processor(images=line_img.convert("RGB"), return_tensors="pt").pixel_values
    pixel_values = pixel_values.to(DEVICE)

    with torch.no_grad():
        generated_ids = model.generate(pixel_values)

    text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
    return text.strip()


# ---------------------------------------------------------------------------
# Full OCR pipeline for one image
# ---------------------------------------------------------------------------

def ocr_image(
    image: Image.Image,
    processor: TrOCRProcessor,
    model: VisionEncoderDecoderModel,
    craft,
    line_threshold: int = 12,
) -> tuple[str, int]:
    """
    Run the full detection + recognition pipeline on one PIL image.
    Returns (full_text, line_count).
    """
    img_w, img_h = image.size

    # --- Stage 1: Detection ---
    boxes = detect_text_boxes(image, craft)
    if not boxes:
        return "", 0

    # --- Group into lines ---
    lines = group_boxes_into_lines(boxes, line_threshold)

    # --- Stage 2: Recognition ---
    recognised_lines = []
    for line_boxes in lines:
        x1, y1, x2, y2 = line_bounding_box(line_boxes)

        # Add padding, clamped to image bounds
        x1 = max(0, x1 - LINE_PAD)
        y1 = max(0, y1 - LINE_PAD)
        x2 = min(img_w, x2 + LINE_PAD)
        y2 = min(img_h, y2 + LINE_PAD)

        if (x2 - x1) < 10 or (y2 - y1) < 5:
            continue

        line_crop = image.crop((x1, y1, x2, y2))
        text = recognise_line(line_crop, processor, model)
        if text:
            recognised_lines.append(text)

    full_text = "\n".join(recognised_lines)
    return full_text, len(recognised_lines)


# ---------------------------------------------------------------------------
# Process image file
# ---------------------------------------------------------------------------

def process_image(
    image_path: str,
    output_path: str,
    processor,
    model,
    craft,
    line_threshold: int,
) -> None:
    print(f"[INFO] Image : {image_path}")
    print(f"[INFO] Output: {output_path}\n")
    print("=" * 60)

    image = Image.open(image_path).convert("RGB")
    print(f"[Image] {image.width}x{image.height}px — detecting text...", end=" ", flush=True)

    t0 = time.time()
    full_text, line_count = ocr_image(image, processor, model, craft, line_threshold)
    elapsed = time.time() - t0

    print(f"done ({elapsed:.1f}s) — {line_count} line(s) recognised\n")
    print("--- Recognised text ---")
    print(full_text if full_text.strip() else "[No text detected]")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"Source : {image_path}\n")
        f.write(f"Model  : {model.config.name_or_path}\n")
        f.write(f"Lines  : {line_count}\n")
        f.write("=" * 60 + "\n\n")
        f.write(full_text)

    print("\n" + "=" * 60)
    print(f"[DONE] Text saved to: {output_path}")


# ---------------------------------------------------------------------------
# Process PDF
# ---------------------------------------------------------------------------

def process_pdf(
    pdf_path: str,
    output_path: str,
    dpi: int,
    processor,
    model,
    craft,
    line_threshold: int,
) -> None:
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    doc.close()

    print(f"[INFO] PDF    : {pdf_path}")
    print(f"[INFO] Pages  : {total_pages}")
    print(f"[INFO] DPI    : {dpi}")
    print(f"[INFO] Model  : {model.config.name_or_path}")
    print(f"[INFO] Output : {output_path}\n")
    print("=" * 60)

    all_results = []

    for page_idx in range(total_pages):
        page_num = page_idx + 1
        print(f"[Page {page_num}/{total_pages}] Rasterising...", end=" ", flush=True)

        t0 = time.time()
        image = pdf_page_to_pil(pdf_path, page_idx, dpi)
        print(f"{image.width}x{image.height}px — running OCR...", end=" ", flush=True)

        full_text, line_count = ocr_image(image, processor, model, craft, line_threshold)
        elapsed = time.time() - t0

        print(f"done ({elapsed:.1f}s) — {line_count} line(s)")
        preview = full_text[:120] if full_text.strip() else "[No text detected]"
        print(f"  {preview}\n")

        all_results.append(f"--- Page {page_num} ---\n{full_text}\n")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"Source : {pdf_path}\n")
        f.write(f"Model  : {model.config.name_or_path}\n")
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
        description="English handwritten OCR — CRAFT detection + TrOCR recognition."
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to image or PDF. Wrap paths with spaces in double quotes.",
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
        "--model", type=str, default=None,
        help=f"HuggingFace model ID (default: {MODEL_LARGE}).",
    )
    parser.add_argument(
        "--small", action="store_true",
        help=f"Use the lighter base model ({MODEL_BASE}) instead of large.",
    )
    parser.add_argument(
        "--line-threshold", type=int, default=12,
        help="Max vertical-centre gap (px) to group word boxes into one line (default: 12).",
    )

    args = parser.parse_args()

    # Resolve model name
    if args.model:
        model_name = args.model
    elif args.small:
        model_name = MODEL_BASE
    else:
        model_name = MODEL_LARGE

    # Resolve input path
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

    # Load models
    processor, model = load_trocr(model_name)
    craft = load_craft()

    # Run OCR
    if suffix == ".pdf":
        process_pdf(
            str(input_path), str(output_path), args.dpi,
            processor, model, craft, args.line_threshold,
        )
    else:
        process_image(
            str(input_path), str(output_path),
            processor, model, craft, args.line_threshold,
        )


if __name__ == "__main__":
    main()
