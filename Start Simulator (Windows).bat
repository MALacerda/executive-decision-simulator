@echo off
REM Double-click to start. The first start needs internet to install; after that it works offline.
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^), then try again.
  pause
  exit /b 1
)
python -c "import streamlit, pandas" >nul 2>nul
if errorlevel 1 (
  echo First start: installing what the simulator needs. This takes a minute and needs internet, once.
  python -m pip install -r requirements.txt
)
python -m streamlit run app.py
pause
