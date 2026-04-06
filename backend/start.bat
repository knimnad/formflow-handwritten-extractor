@echo off
cd /d "%~dp0"
python -W ignore -m uvicorn main:app --reload --port 8000
