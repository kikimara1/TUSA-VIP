@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
".venv\Scripts\python.exe" preview.py --open
if errorlevel 1 goto failed
exit /b
:failed
echo Check Python 3.12, internet access and port 3000.
pause
exit /b 1
