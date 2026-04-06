# FormFlow Handwritten Extractor

A full-stack OCR platform for extracting handwritten values from claim form images and transforming them into structured, editable field data.

The project combines:
- A React + Vite frontend for upload, model selection, and result review.
- A FastAPI backend for validation, OCR orchestration, and schema-based mapping.
- Multiple extraction paths (Gemini Vision, Vision OCR + Gemini mapping, Document AI + Gemini mapping).
- Per-request LLM telemetry logging to CSV (tokens + latency).

## 1. What This Project Solves

Manual claim-form data entry is slow and error-prone. This system automates the hardest part:
- Reading handwritten content from scanned/photographed claim forms.
- Mapping extracted values into known schema fields.
- Returning structured data for human validation or downstream automation.

## 2. Technical Features

- Multi-engine extraction strategy:
  - `gemini`: direct multimodal extraction from image + schema prompt.
  - `vision`: Vision OCR transcript + Gemini schema mapping.
  - `documentai`: Document AI key/value extraction + Gemini schema mapping.
- Form schema abstraction:
  - Each form type is defined by field metadata (`key`, `label`, `section`, `type`, `description`).
- Runtime Gemini model selection:
  - `gemini-2.5-flash`
  - `gemini-2.5-flash-lite`
- Operational observability:
  - CSV logging for every LLM request with request ID, token usage, and timings.
- UX pipeline:
  - Upload image -> extract -> review/edit grouped fields -> proceed.

## 3. System Architecture

### Frontend (`frontend/`)
- React SPA powered by Vite.
- API requests proxied from `localhost:5174` to backend `localhost:8001`.
- Core pages:
  - Upload page (`src/pages/UploadPage.jsx`):
    - Form type selection
    - AI engine selection
    - Gemini model selection
    - Drag/drop, browse, clipboard paste
  - Preview page (`src/pages/PreviewPage.jsx`):
    - Section-based editable field rendering
    - Missing-value visibility before submit

### Backend (`backend/`)
- FastAPI service exposing `/api/*` endpoints.
- Request lifecycle:
  1. Validate model/form/file type/file size.
  2. Resolve form schema.
  3. Route to selected extraction handler.
  4. Normalize output as structured field list.
  5. Return predictable JSON payload.

### Extraction Handlers (`backend/handlers/`)
- `gemini_handler.py`:
  - Uses Gemini REST API `generateContent` with inline image bytes.
  - Parses model output JSON and maps to schema.
- `vision_handler.py`:
  - Vision API `document_text_detection` for OCR text.
  - Gemini maps transcript to field schema.
- `documentai_handler.py`:
  - Document AI Form Parser extracts key/value artifacts.
  - Gemini aligns values to schema fields.

### LLM Logging (`backend/llm_request_logger.py`)
- Writes one row per LLM request to:
  - `backend/logs/llm_requests.csv`
- Header columns:
  - `logged_at_utc`
  - `request_id`
  - `provider`
  - `gemini_model`
  - `files_count`
  - `detections_count`
  - `pairs_count`
  - `reserved_input_tokens`
  - `reserved_output_tokens`
  - `used_input_tokens`
  - `used_output_tokens`
  - `input_tokens`
  - `output_tokens`
  - `total_tokens`
  - `llm_ms`
  - `request_total_ms`

## 4. API Surface

### `GET /api/health`
Returns service health.

### `GET /api/form-types`
Returns supported form schemas.

### `GET /api/models`
Returns available extraction engines and configuration readiness.

### `GET /api/gemini-models`
Returns Gemini variants selectable at runtime.

### `POST /api/extract`
Multipart payload:
- `image`: claim form image (`png`, `jpg`, `bmp`, `tiff`, `webp`)
- `model`: `gemini | vision | documentai`
- `form_type`: schema ID (`motor_claim | motor_onsite`)
- `gemini_model` (optional but recommended):
  - `gemini-2.5-flash`
  - `gemini-2.5-flash-lite`

Response:
- `success`
- `form_type`
- `model`
- `gemini_model`
- `fields[]` where each item includes:
  - `key`
  - `label`
  - `section`
  - `type`
  - `value`

## 5. Form Schema Model

Each form schema is a list of dict objects:
- `key`: stable machine identifier
- `label`: human-friendly UI label
- `section`: grouping key for preview layout
- `type`: input/render type (`text`, `date`, `checkbox`, `textarea`)
- `description`: extraction hint to improve LLM grounding

This design decouples extraction behavior from UI rendering and simplifies adding new claim form templates.

## 6. Tech Stack

### Backend
- Python 3.11+
- FastAPI
- Uvicorn
- python-dotenv
- python-multipart
- Pillow
- requests
- google-generativeai
- google-cloud-vision (optional path)
- google-cloud-documentai (optional path)

### Frontend
- React 18
- React Router
- Axios
- Vite
- Tailwind CSS
- Lucide React

## 7. Local Development Setup

## 7.1 Prerequisites
- Python (Conda environment recommended)
- Node.js + npm
- Gemini API key
- Optional: Google Cloud credentials for Vision/Document AI paths

## 7.2 Environment Files
Create backend env file:
- `backend/.env`

Example:

```env
GEMINI_API_KEY=YOUR_GEMINI_KEY
GEMINI_MODEL=gemini-2.5-flash
# GOOGLE_APPLICATION_CREDENTIALS=C:/path/to/service_account.json
# DOCUMENTAI_PROJECT_ID=your_project
# DOCUMENTAI_LOCATION=us
# DOCUMENTAI_PROCESSOR_ID=your_processor
```

Note: never commit private keys.

## 7.3 Install Dependencies
Backend:

```powershell
cd backend
pip install -r requirements.txt
```

Frontend:

```powershell
cd frontend
npm install
```

## 7.4 Run Services
Backend (port `8001`):

```powershell
cd backend
python -m uvicorn main:app --reload --port 8001
```

Frontend (port `5174`):

```powershell
cd frontend
npm run dev -- --port 5174
```

Open:
- Frontend: `http://localhost:5174`
- Health check: `http://localhost:8001/api/health`

## 8. End-to-End Request Flow

1. User selects:
- form type
- extraction engine
- Gemini variant

2. User uploads image.

3. Frontend sends multipart request to `/api/extract`.

4. Backend validates:
- model exists
- form schema exists
- file MIME allowed
- file size <= 20 MB

5. Handler executes extraction and mapping.

6. LLM call metrics are logged to CSV.

7. Backend returns structured fields.

8. Frontend renders grouped editable results in preview page.

## 9. Telemetry and Performance Analysis

Each LLM request generates one CSV row for:
- Request traceability (`request_id`, UTC timestamp)
- Cost analysis (`input_tokens`, `output_tokens`, `total_tokens`)
- Latency profiling (`llm_ms`, `request_total_ms`)
- Pipeline-specific context (`files_count`, `detections_count`, `pairs_count`)

This makes it easy to build dashboards or run offline analysis for model comparison and optimization.

## 10. Security and Operational Notes

- `backend/.env` is ignored by git.
- API keys should be rotated and scoped appropriately.
- Consider adding:
  - request authentication
  - upload malware scanning
  - rate limiting
  - audit logs for user edits

## 11. Extending the Project

### Add a New Claim Form Type
1. Create schema in `backend/forms/`.
2. Register it in `FORM_SCHEMAS` in `backend/main.py`.
3. It will appear in frontend form type list automatically.

### Add a New Extraction Engine
1. Implement handler in `backend/handlers/` with signature:
   - `(image_bytes, fields, content_type, gemini_model=None)`
2. Register in `MODEL_HANDLERS`.
3. Ensure handler emits one CSV log row per LLM request.

### Add More Gemini Variants
1. Update `GEMINI_MODELS` in `backend/main.py`.
2. Frontend model selector auto-populates from `/api/gemini-models`.

## 12. Project Structure

```text
backend/
  forms/
  handlers/
  logs/
  llm_request_logger.py
  main.py
frontend/
  src/
    api/
    components/
    pages/
  vite.config.js
README.md
```

## 13. Known Limitations

- OCR quality depends on image quality and handwriting legibility.
- Checkbox interpretation can vary by scan clarity and mark style.
- Very large, skewed, or low-contrast images may need preprocessing.

## 14. Recommended Next Steps

- Add confidence scoring per field.
- Add persistent storage for corrected values.
- Add batch processing API for multi-page claim packets.
- Add regression test corpus with expected field outputs.
- Add a benchmark script to compare model variants by token cost and latency.
