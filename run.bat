@echo off
REM Windows: double-click this file
cd /d "%~dp0"
if not exist .venv python -m venv .venv || goto :error
call .venv\Scripts\activate.bat
pip install -r requirements.txt || goto :error
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"
python app.py
:error
pause
