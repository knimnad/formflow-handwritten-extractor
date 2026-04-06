"""
CSV logger for LLM requests.

Writes one row per LLM call to:
    backend/logs/llm_requests.csv
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any
from uuid import uuid4

CSV_COLUMNS = [
    "logged_at_utc",
    "request_id",
    "provider",
    "gemini_model",
    "files_count",
    "detections_count",
    "pairs_count",
    "reserved_input_tokens",
    "reserved_output_tokens",
    "used_input_tokens",
    "used_output_tokens",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "llm_ms",
    "request_total_ms",
]

_LOG_FILE = Path(__file__).resolve().parent / "logs" / "llm_requests.csv"
_LOCK = Lock()


def usage_from_sdk_response(response: Any) -> dict[str, Any]:
    """Extract token metadata from google-generativeai SDK responses."""
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return {}

    input_tokens = getattr(usage, "prompt_token_count", None)
    output_tokens = getattr(usage, "candidates_token_count", None)
    total_tokens = getattr(usage, "total_token_count", None)

    return {
        "reserved_input_tokens": getattr(usage, "cached_content_token_count", None),
        "reserved_output_tokens": None,
        "used_input_tokens": input_tokens,
        "used_output_tokens": output_tokens,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }


def usage_from_rest_response(response_json: dict[str, Any]) -> dict[str, Any]:
    """Extract token metadata from Gemini REST responses."""
    usage = response_json.get("usageMetadata") or {}
    if not usage:
        return {}

    input_tokens = usage.get("promptTokenCount")
    output_tokens = usage.get("candidatesTokenCount")
    total_tokens = usage.get("totalTokenCount")

    return {
        "reserved_input_tokens": usage.get("cachedContentTokenCount"),
        "reserved_output_tokens": None,
        "used_input_tokens": input_tokens,
        "used_output_tokens": output_tokens,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }


def log_llm_request(
    *,
    provider: str,
    gemini_model: str,
    files_count: int | None,
    detections_count: int | None,
    pairs_count: int | None,
    llm_ms: int | None,
    request_total_ms: int | None,
    request_id: str | None = None,
    logged_at_utc: str | None = None,
    reserved_input_tokens: int | None = None,
    reserved_output_tokens: int | None = None,
    used_input_tokens: int | None = None,
    used_output_tokens: int | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    total_tokens: int | None = None,
) -> None:
    """Append one LLM request row to the CSV log file."""
    row = {
        "logged_at_utc": logged_at_utc or datetime.now(timezone.utc).isoformat(),
        "request_id": request_id or str(uuid4()),
        "provider": provider,
        "gemini_model": gemini_model,
        "files_count": files_count,
        "detections_count": detections_count,
        "pairs_count": pairs_count,
        "reserved_input_tokens": reserved_input_tokens,
        "reserved_output_tokens": reserved_output_tokens,
        "used_input_tokens": used_input_tokens,
        "used_output_tokens": used_output_tokens,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "llm_ms": llm_ms,
        "request_total_ms": request_total_ms,
    }

    with _LOCK:
        _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        write_header = not _LOG_FILE.exists() or _LOG_FILE.stat().st_size == 0

        with _LOG_FILE.open("a", newline="", encoding="utf-8") as fp:
            writer = csv.DictWriter(fp, fieldnames=CSV_COLUMNS)
            if write_header:
                writer.writeheader()
            writer.writerow({key: _to_csv_value(row.get(key)) for key in CSV_COLUMNS})


def _to_csv_value(value: Any) -> str:
    if value is None:
        return ""
    return str(value)
