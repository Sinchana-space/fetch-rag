@echo off
rem Double-click to start Fetch. It opens in your browser at http://localhost:8501
rem Keep this window open while you use the app; close it to stop Fetch.
title Fetch
cd /d "%~dp0"

set "PY=C:\dq-venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Could not find Fetch's Python environment.
  echo Follow the "Setup" steps in README.md first, then double-click run.bat again.
  pause
  exit /b 1
)

if not exist ".env" (
  echo Note: no .env file found, so Fetch runs in retrieval-only mode ^(no written answers^).
  echo Add GEMINI_API_KEY=... to a .env file to turn on answers. See README.md.
  echo.
)

echo Starting Fetch... your browser will open in a few seconds.
echo The first start can take a minute while the search model loads.
"%PY%" -m streamlit run app.py --server.headless false --browser.gatherUsageStats false
echo.
echo Fetch has stopped.
pause
