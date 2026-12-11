@echo off
cd /d "%~dp0"
title LESS Workplace Server
echo Starting LESS Workplace...
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8002 --env-file .env
echo.
echo Server stopped.
pause
