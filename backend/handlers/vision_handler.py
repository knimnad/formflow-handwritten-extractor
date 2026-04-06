"""
Google Cloud Vision API Handler
================================
Stage 1: Calls Vision API DOCUMENT_TEXT_DETECTION to get a full OCR
         transcript of the image (handles handwriting well).
Stage 2: Passes that transcript to Gemini Flash to map the raw text
         to the structured field schema.

This two-step approach lets us compare Vision API's OCR quality
against Gemini's native vision while still producing structured output.

Required .env:
    GOOGLE_APPLICATION_CREDENTIALS=C:/path/to/service_account.json
    GEMINI_API_KEY=...   (used for the mapping step)
"""

import json
import os
import time
from uuid import uuid4

from llm_request_logger import log_llm_request, usage_from_sdk_response


def extract_with_vision(
    image_bytes: bytes,
    fields: list[dict],
    content_type: str,
    gemini_model: str | None = None,
) -> list[dict]:
    """Extract handwritten fields using Vision API OCR + Gemini mapping."""
    # ── Lazy import so missing package gives a clear error ──────────────────
    try:
        from google.cloud import vision as gv
    except ImportError:
        raise ImportError(
            "google-cloud-vision is not installed. "
            "Run: pip install google-cloud-vision"
        )

    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not credentials_path:
        raise ValueError(
            "GOOGLE_APPLICATION_CREDENTIALS is not set. "
            "Point it to your Google Cloud service account JSON key file in backend/.env."
        )

    # ── Stage 1: Vision API OCR ──────────────────────────────────────────────
    client = gv.ImageAnnotatorClient()
    vision_image = gv.Image(content=image_bytes)
    response = client.document_text_detection(image=vision_image)

    if response.error.message:
        raise RuntimeError(f"Vision API error: {response.error.message}")

    detections_count = len(response.text_annotations) if response.text_annotations else 0

    full_text: str = (
        response.full_text_annotation.text if response.full_text_annotation else ""
    )
    if not full_text.strip():
        # Return all nulls if Vision found nothing
        return _empty_result(fields)

    # ── Stage 2: Gemini maps the raw OCR text to the field schema ───────────
    return _map_text_to_fields(
        full_text,
        fields,
        gemini_model=gemini_model,
        detections_count=detections_count,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _map_text_to_fields(
    full_text: str,
    fields: list[dict],
    gemini_model: str | None,
    detections_count: int,
) -> list[dict]:
    """Use Gemini to extract structured field values from raw OCR text."""
    try:
        import google.generativeai as genai
    except ImportError:
        raise ImportError(
            "google-generativeai is not installed. Run: pip install google-generativeai"
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set (needed for the Vision API mapping step). "
            "Add it to backend/.env."
        )

    request_id = str(uuid4())
    request_started = time.perf_counter()
    model_name = gemini_model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)

    field_lines = "\n".join(
        f'  "{f["key"]}":  {f["label"]}'
        + (f'  —  {f["description"]}' if f.get("description") else "")
        for f in fields
    )
    empty_json = json.dumps({f["key"]: None for f in fields}, indent=2, ensure_ascii=False)

    prompt = f"""\
The following text was extracted by OCR from a handwritten insurance claim form.
The text contains both pre-printed form labels and the handwritten answers filled by the claimant.

--- OCR TEXT ---
{full_text}
--- END ---

Map this text to the form fields listed below.
Extract ONLY the handwritten values (answers written by the claimant, not the printed labels).

Fields:
{field_lines}

Rules:
1. Return null for fields that appear blank or were not filled.
2. For checkboxes, return the text of the ticked option.
3. Return ONLY valid JSON — no markdown, no explanation.

{empty_json}"""

    llm_started = time.perf_counter()
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(temperature=0),
        )
    except Exception:
        llm_ms = int((time.perf_counter() - llm_started) * 1000)
        request_total_ms = int((time.perf_counter() - request_started) * 1000)
        log_llm_request(
            request_id=request_id,
            provider="gemini",
            gemini_model=model_name,
            files_count=0,
            detections_count=detections_count,
            pairs_count=None,
            llm_ms=llm_ms,
            request_total_ms=request_total_ms,
        )
        raise

    extracted = _parse_json(response.text)
    result = []
    for field in fields:
        key = field["key"]
        raw_value = extracted.get(key)
        value = None if raw_value in (None, "null", "") else raw_value
        result.append({
            "key": key,
            "label": field["label"],
            "section": field.get("section", ""),
            "type": field.get("type", "text"),
            "value": value,
        })

    llm_ms = int((time.perf_counter() - llm_started) * 1000)
    request_total_ms = int((time.perf_counter() - request_started) * 1000)
    usage = usage_from_sdk_response(response)

    log_llm_request(
        request_id=request_id,
        provider="gemini",
        gemini_model=model_name,
        files_count=0,
        detections_count=detections_count,
        pairs_count=None,
        llm_ms=llm_ms,
        request_total_ms=request_total_ms,
        **usage,
    )

    return result


def _parse_json(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        parts = text.split("```")
        inner = parts[1]
        if inner.startswith("json"):
            inner = inner[4:]
        text = inner.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def _empty_result(fields: list[dict]) -> list[dict]:
    return [
        {
            "key": f["key"],
            "label": f["label"],
            "section": f.get("section", ""),
            "type": f.get("type", "text"),
            "value": None,
        }
        for f in fields
    ]
