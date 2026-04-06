"""
Gemini API Handler
==================
Sends the form image directly to Gemini with a structured prompt
listing all field keys and descriptions. Gemini returns a JSON
object whose keys match the field schema — one API call, highest accuracy.

This handler uses Gemini REST API calls with an explicit API key.

Required .env:
    GEMINI_API_KEY=...
    GEMINI_MODEL=gemini-2.5-flash   (optional, defaults to gemini-2.5-flash)
"""

import base64
import json
import os
import time
from uuid import uuid4

import requests

from llm_request_logger import log_llm_request, usage_from_rest_response


def extract_with_gemini(
    image_bytes: bytes,
    fields: list[dict],
    content_type: str,
    gemini_model: str | None = None,
) -> list[dict]:
    """Extract handwritten field values using Gemini vision model."""
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip().strip('"').strip("'")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it to backend/.env (see .env.example)."
        )

    request_id = str(uuid4())
    request_started = time.perf_counter()
    model_name = gemini_model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    prompt = _build_prompt(fields)
    mime_type = content_type or "image/jpeg"

    llm_started = time.perf_counter()
    try:
        response_json = _call_gemini_generate_content(
            model_name=model_name,
            api_key=api_key,
            prompt=prompt,
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
    except Exception:
        llm_ms = int((time.perf_counter() - llm_started) * 1000)
        request_total_ms = int((time.perf_counter() - request_started) * 1000)
        log_llm_request(
            request_id=request_id,
            provider="gemini",
            gemini_model=model_name,
            files_count=1,
            detections_count=None,
            pairs_count=None,
            llm_ms=llm_ms,
            request_total_ms=request_total_ms,
        )
        raise

    extracted_text = _extract_text_from_response(response_json)
    extracted = _parse_json_response(extracted_text)
    result = _map_to_field_list(extracted, fields)

    llm_ms = int((time.perf_counter() - llm_started) * 1000)
    request_total_ms = int((time.perf_counter() - request_started) * 1000)
    filled_count = sum(1 for item in result if item.get("value") not in (None, ""))
    usage = usage_from_rest_response(response_json)

    log_llm_request(
        request_id=request_id,
        provider="gemini",
        gemini_model=model_name,
        files_count=1,
        detections_count=filled_count,
        pairs_count=None,
        llm_ms=llm_ms,
        request_total_ms=request_total_ms,
        **usage,
    )

    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _call_gemini_generate_content(
    model_name: str,
    api_key: str,
    prompt: str,
    image_bytes: bytes,
    mime_type: str,
) -> dict:
    """Call Gemini REST API with text + inline image parts."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": base64.b64encode(image_bytes).decode("utf-8"),
                        }
                    },
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0,
        },
    }

    try:
        response = requests.post(
            url,
            params={"key": api_key},
            json=payload,
            timeout=120,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Gemini request failed: {exc}")

    if response.status_code != 200:
        detail = response.text
        try:
            error_obj = response.json().get("error", {})
            detail = error_obj.get("message") or detail
        except Exception:
            pass
        raise RuntimeError(f"Gemini API error ({response.status_code}): {detail}")

    try:
        return response.json()
    except ValueError as exc:
        raise RuntimeError(f"Gemini API returned invalid JSON: {exc}")


def _extract_text_from_response(response_json: dict) -> str:
    """Extract concatenated text from Gemini response parts."""
    candidates = response_json.get("candidates") or []
    if not candidates:
        prompt_feedback = response_json.get("promptFeedback") or {}
        raise RuntimeError(
            f"Gemini returned no candidates. promptFeedback={prompt_feedback}"
        )

    parts = ((candidates[0].get("content") or {}).get("parts") or [])
    text_chunks = [p.get("text", "") for p in parts if isinstance(p, dict)]
    text = "\n".join(chunk for chunk in text_chunks if chunk).strip()

    if not text:
        raise RuntimeError("Gemini returned an empty text response.")

    return text


def _build_prompt(fields: list[dict]) -> str:
    """Craft a structured extraction prompt that lists every field the AI must find."""
    field_lines = "\n".join(
        f'  "{f["key"]}":  {f["label"]}'
        + (f'  —  {f["description"]}' if f.get("description") else "")
        for f in fields
    )
    empty_json = json.dumps({f["key"]: None for f in fields}, indent=2, ensure_ascii=False)

    return f"""\
You are analysing a scanned / photographed insurance claim form.
The form contains both PRE-PRINTED text (labels, instructions, logos) and HANDWRITTEN text (filled in by the claimant).

Your task: extract ONLY the handwritten / hand-filled values and return them as a JSON object.

Fields to extract:
{field_lines}

Rules:
1. Extract ONLY handwritten content — ignore all pre-printed labels, logos, and form instructions.
2. Return null for any field that is blank or was not filled in.
3. For checkbox fields, return the text label of the option that is ticked/checked.
4. Preserve the exact handwritten spelling, abbreviations, and formatting.
5. Return ONLY a valid JSON object — no markdown fences, no explanation, nothing else.

Fill in the following JSON with the extracted values (replace null where content exists):
{empty_json}"""


def _parse_json_response(raw: str) -> dict:
    """Parse Gemini's JSON response, stripping any markdown fences if present."""
    text = raw.strip()

    # Strip markdown code fences  e.g. ```json ... ```
    if text.startswith("```"):
        parts = text.split("```")
        # parts[1] is inside the fences; strip language tag if present
        inner = parts[1]
        if inner.startswith("json"):
            inner = inner[4:]
        text = inner.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Return raw text in a fallback key so nothing is silently lost
        return {"_raw_response": text}


def _map_to_field_list(extracted: dict, fields: list[dict]) -> list[dict]:
    """Combine extracted values with field metadata into the final output list."""
    result = []
    for field in fields:
        key = field["key"]
        raw_value = extracted.get(key)

        # Normalise: treat the string "null" as missing
        value = None if raw_value in (None, "null", "") else raw_value

        result.append({
            "key": key,
            "label": field["label"],
            "section": field.get("section", ""),
            "type": field.get("type", "text"),
            "value": value,
        })
    return result
