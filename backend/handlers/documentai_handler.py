"""
Google Document AI Handler
============================
Uses Document AI's Form Parser processor to extract form fields
directly from the image/PDF. Document AI returns key-value pairs;
we then use Gemini to align those pairs to our typed field schema.

Required .env:
    GOOGLE_APPLICATION_CREDENTIALS=C:/path/to/service_account.json
    DOCUMENTAI_PROJECT_ID=your_gcp_project_id
    DOCUMENTAI_LOCATION=us          (default: us)
    DOCUMENTAI_PROCESSOR_ID=your_form_parser_processor_id

How to get a processor ID:
    1. Go to  https://console.cloud.google.com/ai/document-ai
    2. Create a "Form Parser" processor
    3. Copy the processor ID from the processor details page
"""

import json
import os
import time
from uuid import uuid4

from llm_request_logger import log_llm_request, usage_from_sdk_response


def extract_with_documentai(
    image_bytes: bytes,
    fields: list[dict],
    content_type: str,
    gemini_model: str | None = None,
) -> list[dict]:
    """Extract handwritten fields using Document AI Form Parser."""
    # ── Lazy import ──────────────────────────────────────────────────────────
    try:
        from google.cloud import documentai
    except ImportError:
        raise ImportError(
            "google-cloud-documentai is not installed. "
            "Run: pip install google-cloud-documentai"
        )

    project_id = os.getenv("DOCUMENTAI_PROJECT_ID")
    location = os.getenv("DOCUMENTAI_LOCATION", "us")
    processor_id = os.getenv("DOCUMENTAI_PROCESSOR_ID")

    if not project_id or not processor_id:
        raise ValueError(
            "DOCUMENTAI_PROJECT_ID and DOCUMENTAI_PROCESSOR_ID must be set in backend/.env. "
            "See .env.example for instructions."
        )

    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not credentials_path:
        raise ValueError(
            "GOOGLE_APPLICATION_CREDENTIALS is not set. "
            "Point it to your Google Cloud service account JSON key file."
        )

    # ── Stage 1: Document AI Form Parser ────────────────────────────────────
    client = documentai.DocumentProcessorServiceClient()
    processor_name = client.processor_path(project_id, location, processor_id)

    mime = content_type if content_type else "image/jpeg"
    raw_document = documentai.RawDocument(content=image_bytes, mime_type=mime)
    request = documentai.ProcessRequest(name=processor_name, raw_document=raw_document)

    result = client.process_document(request=request)
    document = result.document

    # ── Collect key-value pairs from form fields ─────────────────────────────
    raw_pairs: dict[str, str] = {}

    for page in document.pages:
        for form_field in page.form_fields:
            key_text = _get_text(form_field.field_name, document)
            val_text = _get_text(form_field.field_value, document)
            if key_text:
                raw_pairs[key_text.strip()] = val_text.strip()

    # Also capture top-level entities (some processors expose these)
    for entity in document.entities:
        if entity.type_ and entity.mention_text:
            raw_pairs[entity.type_] = entity.mention_text.strip()

    full_text = document.text or ""

    # ── Stage 2: Map collected pairs to the typed field schema ───────────────
    return _map_pairs_to_schema(
        raw_pairs,
        full_text,
        fields,
        gemini_model=gemini_model,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_text(element, document) -> str:
    """Reconstruct element text from Document AI text anchors."""
    try:
        response_text = ""
        for segment in element.text_anchor.text_segments:
            start = int(segment.start_index) if segment.start_index else 0
            end = int(segment.end_index)
            response_text += document.text[start:end]
        return response_text
    except Exception:
        return ""


def _map_pairs_to_schema(
    raw_pairs: dict,
    full_text: str,
    fields: list[dict],
    gemini_model: str | None,
) -> list[dict]:
    """Use Gemini to align Document AI key-value pairs to the typed field schema."""
    try:
        import google.generativeai as genai
    except ImportError:
        raise ImportError(
            "google-generativeai is not installed. Run: pip install google-generativeai"
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set (needed for field-mapping step).")

    request_id = str(uuid4())
    request_started = time.perf_counter()
    model_name = gemini_model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)

    pairs_text = "\n".join(f'  "{k}": "{v}"' for k, v in raw_pairs.items()) or "(none detected)"
    field_lines = "\n".join(
        f'  "{f["key"]}":  {f["label"]}'
        + (f'  —  {f["description"]}' if f.get("description") else "")
        for f in fields
    )
    empty_json = json.dumps({f["key"]: None for f in fields}, indent=2, ensure_ascii=False)

    prompt = f"""\
Document AI extracted the following key-value pairs from an insurance claim form:
{pairs_text}

Full OCR text (for context):
{full_text[:3000]}

Map these to the typed form schema below.
Use the most relevant extracted value for each field; return null if no match is found.

Schema fields:
{field_lines}

Return ONLY valid JSON — no markdown, no explanation:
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
            detections_count=None,
            pairs_count=len(raw_pairs),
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
        detections_count=None,
        pairs_count=len(raw_pairs),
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
