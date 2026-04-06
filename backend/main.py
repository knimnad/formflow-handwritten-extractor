"""
Insurance Form OCR — FastAPI Backend
======================================
Handles image upload, routes to the selected AI model,
and returns structured question-answer pairs extracted from
the handwritten insurance form.

Start server:
    cd backend
    uvicorn main:app --reload --port 8001
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env — try backend/ directory first, then workspace root as fallback
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path, override=True)
# Also load root-level .env (does not override already-set values)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
print(f"[ENV] GEMINI_API_KEY loaded: {bool(os.getenv('GEMINI_API_KEY'))}")

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from handlers.gemini_handler import extract_with_gemini
from handlers.vision_handler import extract_with_vision
from handlers.documentai_handler import extract_with_documentai
from forms.motor_claim_form import MOTOR_CLAIM_FIELDS
from forms.motor_onsite_claim_form import MOTOR_ONSITE_FIELDS

# ---------------------------------------------------------------------------
app = FastAPI(
    title="Insurance Form OCR API",
    description="Extracts handwritten fields from Amana Takaful insurance forms",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174", "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FORM_SCHEMAS: dict[str, list] = {
    "motor_claim": MOTOR_CLAIM_FIELDS,
    "motor_onsite": MOTOR_ONSITE_FIELDS,
}

MODEL_HANDLERS = {
    "gemini": extract_with_gemini,
    "vision": extract_with_vision,
    "documentai": extract_with_documentai,
}

GEMINI_MODELS = [
    {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash"},
    {"id": "gemini-2.5-flash-lite", "name": "Gemini 2.5 Flash Lite"},
]

ALLOWED_GEMINI_MODELS = {model["id"] for model in GEMINI_MODELS}

ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/bmp",
    "image/tiff",
    "image/webp",
}

MAX_FILE_SIZE_MB = 20


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/form-types")
def get_form_types():
    """Return available form type definitions."""
    return [
        {"id": "motor_claim",  "name": "Motor Claim Form"},
        {"id": "motor_onsite", "name": "Motor Onsite Claim Form"},
    ]


@app.get("/api/models")
def get_models():
    """Return available AI models with configuration status."""
    return [
        {
            "id": "gemini",
            "name": "Gemini API",
            "description": "Google Gemini Vision — Best accuracy, recommended",
            "configured": bool(os.getenv("GEMINI_API_KEY")),
        },
        {
            "id": "vision",
            "name": "Google Vision API",
            "description": "Cloud Vision OCR + Gemini field mapping",
            "configured": bool(os.getenv("GOOGLE_APPLICATION_CREDENTIALS")),
        },
        {
            "id": "documentai",
            "name": "Document AI",
            "description": "Google Document AI Enterprise OCR (requires processor setup)",
            "configured": bool(
                os.getenv("DOCUMENTAI_PROJECT_ID") and os.getenv("DOCUMENTAI_PROCESSOR_ID")
            ),
        },
    ]


@app.get("/api/gemini-models")
def get_gemini_models():
    """Return Gemini model variants available for extraction."""
    return GEMINI_MODELS


@app.post("/api/extract")
async def extract(
    image: UploadFile = File(...),
    model: str = Form(...),
    form_type: str = Form(...),
    gemini_model: str | None = Form(None),
):
    """
    Extract handwritten fields from a form image.

    Body (multipart/form-data):
        image      : image file (PNG, JPG, BMP, TIFF, WebP)
        model      : AI model id — gemini | vision | documentai
        form_type  : form schema id — motor_claim | motor_onsite

    Returns:
        { success, form_type, model, fields: [{key, label, section, type, value}] }
    """
    if model not in MODEL_HANDLERS:
        raise HTTPException(status_code=400, detail=f"Unknown model: '{model}'. Choose from: {list(MODEL_HANDLERS)}")
    if form_type not in FORM_SCHEMAS:
        raise HTTPException(status_code=400, detail=f"Unknown form type: '{form_type}'. Choose from: {list(FORM_SCHEMAS)}")
    if gemini_model and gemini_model not in ALLOWED_GEMINI_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown gemini_model: '{gemini_model}'. Choose from: {sorted(ALLOWED_GEMINI_MODELS)}",
        )

    content_type = image.content_type or "image/jpeg"
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {content_type}")

    contents = await image.read()
    if len(contents) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {MAX_FILE_SIZE_MB} MB.")

    fields = FORM_SCHEMAS[form_type]
    handler = MODEL_HANDLERS[model]

    try:
        result = handler(contents, fields, content_type, gemini_model=gemini_model)
    except ValueError as exc:
        # Configuration/credential issues
        raise HTTPException(status_code=503, detail=str(exc))
    except ImportError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {exc}")

    return {
        "success": True,
        "form_type": form_type,
        "model": model,
        "gemini_model": gemini_model,
        "fields": result,
    }
