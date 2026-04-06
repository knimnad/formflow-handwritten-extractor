# Handwritten Insurance Form OCR Web App

## 1. Project Overview
This project is a full-stack web application that extracts handwritten text from insurance claim forms and converts it into structured digital data.

The system is designed for form-processing workflows where users currently read handwritten forms manually and retype the data. Instead of manual entry, this app automates extraction and presents the results in editable fields.

## 2. What We Are Building
We are building an AI-powered OCR pipeline for insurance forms with these goals:
- Upload a scanned/photo image of a filled claim form.
- Detect and read handwritten answers from the image.
- Map extracted values to predefined form fields.
- Show results in a clean review screen where users can correct values before final submission.

Current form support:
- Motor Claim Form
- Motor Onsite Claim Form

## 3. Purpose of the Project
The purpose is to improve speed, consistency, and accuracy in claim data capture.

Main business value:
- Reduce manual data entry time.
- Reduce human errors in transcription.
- Create a structured dataset from unstructured handwritten forms.
- Build a foundation for future direct database integration and automated claim workflows.

## 4. High-Level Architecture
The application has two main parts:

1. Frontend (React + Vite)
- Form image upload UI (drag-and-drop, browse, and paste support).
- Model selection and form-type selection.
- Preview/edit page for extracted values.

2. Backend (FastAPI)
- REST API endpoints for health checks, available models, available form types, and extraction.
- Validation for file type and size.
- Routing logic to selected extraction engine.
- Unified response format for frontend rendering.

## 5. End-to-End Workflow
1. User selects a form type and OCR model.
2. User uploads an image (JPEG/PNG/BMP/TIFF/WebP).
3. Frontend sends multipart request to backend `/api/extract`.
4. Backend validates input and routes to the selected AI handler.
5. AI handler extracts text and maps it to schema keys.
6. Backend returns structured JSON field values.
7. Frontend displays grouped editable fields in preview.
8. User can review/correct values and proceed (DB step placeholder for next phase).

## 6. OCR / AI Extraction Strategy
The system supports three model paths:

### A) Gemini Vision (recommended)
- Sends image + structured prompt directly to Gemini.
- Gemini returns JSON aligned to the form schema.
- Best single-call quality for handwritten extraction.

### B) Google Vision + Gemini Mapping
- Step 1: Google Cloud Vision performs OCR on the image.
- Step 2: Gemini maps OCR transcript to schema fields.
- Useful for comparing OCR quality and fallback behavior.

### C) Google Document AI + Gemini Mapping
- Step 1: Document AI Form Parser extracts key-value candidates.
- Step 2: Gemini aligns extracted pairs to typed schema.
- Enterprise-oriented option for form-heavy pipelines.

## 7. Form Schema Design
A key part of this project is typed form schema definitions in backend form modules.
Each field includes:
- key: stable identifier used in JSON mapping
- label: UI display text
- section: grouping for preview page layout
- type: text/textarea/checkbox/date
- description: AI hint to improve extraction accuracy

This schema-driven design makes it easy to:
- Add new forms
- Keep frontend and backend aligned
- Improve prompt precision without changing UI logic

## 8. Technology Stack

### Frontend
- React 18
- React Router DOM
- Axios
- Tailwind CSS
- Vite
- Lucide React icons

### Backend
- FastAPI
- Uvicorn
- Python Multipart
- Python Dotenv
- Pillow

### AI / Cloud Services
- Google Gemini API (`google-generativeai`)
- Google Cloud Vision API (`google-cloud-vision`)
- Google Cloud Document AI (`google-cloud-documentai`)

### Development Environment
- Node.js + npm (frontend)
- Python virtual environment / Conda (backend)
- Environment variables for API keys and cloud credentials

## 9. Key Features Implemented
- Multi-model OCR engine selection.
- Multi-form support with schema-based extraction.
- File validation (type + size limits).
- User-friendly upload (drag/drop + paste support).
- Config status visibility for AI model readiness.
- Structured preview and manual correction flow.
- CORS and local dev proxy for smooth frontend-backend integration.

## 10. Current Status and Next Steps
Current status:
- Core extraction workflow is functional end-to-end.
- UI supports extraction review and correction.
- Backend supports multiple OCR strategies.

Next improvements:
- Persist corrected output to a database.
- Add confidence scoring per extracted field.
- Add audit logs for extraction and user edits.
- Add export features (JSON/CSV/PDF).
- Expand support for additional insurance form templates.

## 11. Presentation Summary (Short Version)
This project is an AI-powered handwritten form digitization platform for insurance claims. It combines a React frontend and FastAPI backend, with Gemini/Vision/Document AI extraction paths, to convert scanned handwritten forms into structured editable data. The main objective is to reduce manual data entry effort, improve processing speed, and prepare claim data for automation-ready workflows.
