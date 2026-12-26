@echo off
setlocal
cd /d "%~dp0"
set "HOST=127.0.0.1"
set "PORT=3000"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
echo Open http://127.0.0.1:3000 in your browser. Keep this window open.
".venv\Scripts\python.exe" server.py
if errorlevel 1 goto failed
exit /b
:failed
echo Check Python 3.12, internet access and port 3000.
pause
exit /b 1
